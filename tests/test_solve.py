import asyncio
import json

import pytest

import serve
from engineer import loop


class FakeSession:
  instruction = "Write the settlement memo to /app/files/memo.docx"
  workdir = "/app"
  mcp_servers = []
  final_message = ""

  def __init__(self):
    self.logs = []

  def time_left(self):
    return None

  async def log(self, text):
    self.logs.append(text)

  async def exec(self, command, timeout_sec=120):
    return {"exit_code": 0, "output": "./files/boring_logs.pdf\n./files/plan.pdf\n"}


def scripted(replies, seen):
  async def agent(session, messages, tools, until, final=False, mcp=None):
    seen.append({"system": messages[0]["content"], "user": messages[-1]["content"], "tools": tools, "mcp": mcp})
    return replies.pop(0)

  return agent


@pytest.fixture
def run(monkeypatch, capsys):
  def go(replies):
    seen = []
    monkeypatch.setattr(loop, "agent", scripted(list(replies), seen))
    session = FakeSession()
    result = asyncio.run(serve.solve(session))
    records = [line.split(" ", 2) for line in capsys.readouterr().err.splitlines() if line.startswith("PE ")]
    return result, seen, session, {kind: json.loads(data) for _, kind, data in records}

  return go


BP = json.dumps({"outcome": ["memo exists"], "checks": ["recompute"], "predictions": {"score": 0.6}})


def test_blueprint_reaches_worker_and_verifier(run):
  result, seen, session, records = run([BP, "brief v1", "PASS"])
  assert result == "brief v1"
  planner, worker, verifier = seen
  assert planner["tools"] == loop.READ_ONLY
  assert '"discipline": "civil"' in planner["user"]
  assert "### Done when\n1. memo exists" in worker["user"]
  assert "### Checks that prove it" in verifier["user"]
  assert records["blueprint"]["predictions"]["score"] == 0.6
  assert records["classify"]["tier"] == "low"
  assert records["done"]["fix_rounds"] == 0


def test_gaps_trigger_a_fix_round_within_budget(run):
  # low tier allows one fix round, so the second verdict is never asked for
  result, seen, _, records = run([BP, "brief v1", "1. memo lacks units", "brief v2"])
  assert result == "brief v2"
  assert len(seen) == 4
  assert "memo lacks units" in seen[-1]["user"]
  assert records["done"]["fix_rounds"] == 1


def test_unparsed_plan_is_passed_through(run):
  _, seen, session, records = run(["just do it carefully", "brief", "PASS"])
  assert seen[1]["user"].endswith("## Blueprint\njust do it carefully")
  assert records["blueprint"]["raw"] == "just do it carefully"
  assert any("not parsed" in line for line in session.logs)


def test_roles_get_reader_and_writer_mcp_views(run, monkeypatch):
  from engineer import mcp

  class FakeServer:
    name = "docs"

    async def call(self, name, args):
      return f"called {name}"

  async def connect(session):
    catalog = mcp.Catalog()
    server = FakeServer()
    catalog.entries = {"docs__get_page": (server, {"name": "get_page"}), "docs__edit_page": (server, {"name": "edit_page"})}
    return catalog

  monkeypatch.setattr(mcp.Catalog, "connect", connect)
  _, seen, _, records = run([BP, "brief", "PASS"])
  planner, worker, verifier = seen
  assert planner["mcp"].names == {"docs__get_page"} == verifier["mcp"].names
  assert worker["mcp"].names == {"docs__get_page", "docs__edit_page"}
  assert "functions named <server>__<tool>" in worker["system"]
  assert (records["classify"]["mcp_tools"], records["classify"]["mcp_read_tools"]) == (2, 1)
