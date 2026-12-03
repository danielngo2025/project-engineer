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
    if command.startswith("find "):
      return {"exit_code": 0, "output": "./files/boring_logs.pdf\n./files/plan.pdf\n"}
    return {"exit_code": 1, "output": ""}  # every proof command finds its defect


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
CLEAN = '{"findings": []}'
GAP = json.dumps({"findings": [{
    "severity": "medium", "where": "memo.docx", "claim": "settlement lacks units",
    "proof": {"command": "grep -q ' mm' memo.txt"},
}]})


def test_blueprint_reaches_worker_and_lenses(run):
  result, seen, session, records = run([BP, "brief v1", CLEAN, CLEAN])
  assert result == "brief v1"
  planner, worker, *lenses = seen
  assert planner["tools"] == loop.READ_ONLY
  assert '"discipline": "civil"' in planner["user"]
  assert "### Done when\n1. memo exists" in worker["user"]
  assert len(lenses) == 2  # low tier: completeness and deliverable
  assert all("### Checks that prove it" in lens["user"] for lens in lenses)
  assert records["blueprint"]["predictions"]["score"] == 0.6
  assert records["classify"]["tier"] == "low"
  assert records["review"]["blocking"] == 0
  assert records["review"]["unread"] == []
  assert records["done"]["fix_rounds"] == 0


def test_unreadable_lens_reply_is_recorded(run):
  _, _, _, records = run([BP, "brief", "looks fine to me", CLEAN])
  assert records["review"]["unread"] == ["completeness"]


def test_proven_gap_triggers_a_fix_round_within_budget(run):
  # low tier allows one fix round, so the fixed work is not reviewed again
  result, seen, _, records = run([BP, "brief v1", GAP, CLEAN, "brief v2"])
  assert result == "brief v2"
  assert len(seen) == 5
  assert "settlement lacks units" in seen[-1]["user"]
  assert "must exit 0" in seen[-1]["user"]
  assert records["review"]["lenses"]["completeness"]["proven"] == 1
  assert records["done"]["fix_rounds"] == 1


def test_unparsed_plan_is_passed_through(run):
  _, seen, session, records = run(["just do it carefully", "brief", CLEAN, CLEAN])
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
  _, seen, _, records = run([BP, "brief", CLEAN, CLEAN, CLEAN])
  planner, worker, *lenses = seen
  assert planner["mcp"].names == {"docs__get_page"}
  assert all(lens["mcp"].names == {"docs__get_page"} for lens in lenses)
  assert worker["mcp"].names == {"docs__get_page", "docs__edit_page"}
  assert "functions named <server>__<tool>" in worker["system"]
  assert (records["classify"]["mcp_tools"], records["classify"]["mcp_read_tools"]) == (2, 1)
