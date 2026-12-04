import asyncio
import json

import pytest

import harness
from engineer import loop


class FakeSession:
  instruction = "Write the settlement memo to /app/files/memo.docx"
  workdir = "/app"
  mcp_servers = []
  final_message = ""

  def __init__(self):
    self.logs, self.files, self.codes = [], {}, {}

  async def write_file(self, path, content):
    self.files[path] = content
    return len(content)

  def time_left(self):
    return None

  async def log(self, text):
    self.logs.append(text)

  async def exec(self, command, timeout_sec=120):
    if command.startswith("find "):
      return {"exit_code": 0, "output": "./files/boring_logs.pdf\n./files/plan.pdf\n"}
    if command in self.codes:
      return {"exit_code": self.codes[command].pop(0), "output": "FAILED: settlement 31 mm > 25 mm"}
    return {"exit_code": 1, "output": ""}  # every lens proof command finds its defect


def scripted(replies, seen):
  async def agent(session, messages, tools, until, final=False, mcp=None, max_steps=None):
    seen.append({"system": messages[0]["content"], "user": messages[-1]["content"], "tools": tools, "mcp": mcp})
    return replies.pop(0)

  return agent


@pytest.fixture
def run(monkeypatch, capsys):
  def go(replies, codes=None):
    seen = []
    monkeypatch.setattr(loop, "agent", scripted(list(replies), seen))
    session = FakeSession()
    session.codes = codes or {}
    result = asyncio.run(harness.solve_full(session))
    records = [line.split(" ", 2) for line in capsys.readouterr().err.splitlines() if line.startswith("PE ")]
    return result, seen, session, {kind: json.loads(data) for _, kind, data in records}

  return go


BP = json.dumps({"outcome": ["memo exists"], "checks": ["recompute"], "predictions": {"score": 0.6}})
CLEAN = '{"findings": []}'
NOCHECKS = '{"checks": []}'
CHECK = json.dumps({"checks": [{"name": "Settlement limit", "kind": "property", "hard": True, "script": "assert False"}]})
RUN = "python3 /tmp/pe-checks/_run.py /tmp/pe-checks/settlement_limit.py"
GAP = json.dumps({"findings": [{
    "severity": "medium", "where": "memo.docx", "claim": "settlement lacks units",
    "proof": {"command": "grep -q ' mm' memo.txt"},
}]})


def test_blueprint_reaches_worker_and_lenses(run):
  result, seen, session, records = run([BP, NOCHECKS, "brief v1", CLEAN, CLEAN])
  assert result == "brief v1"
  planner, tester, worker, *lenses = seen
  assert planner["tools"] == loop.READ_ONLY == tester["tools"]
  assert "These checks run on your deliverables" not in worker["user"]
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
  _, _, _, records = run([BP, NOCHECKS, "brief", "looks fine to me", CLEAN])
  assert records["review"]["unread"] == ["completeness"]


def test_proven_gap_triggers_a_fix_round_within_budget(run):
  # low tier allows one fix round, so the fixed work is not reviewed again
  result, seen, _, records = run([BP, NOCHECKS, "brief v1", GAP, CLEAN, "brief v2"])
  assert result == "brief v2"
  assert len(seen) == 6
  assert "settlement lacks units" in seen[-1]["user"]
  assert "must exit 0" in seen[-1]["user"]
  assert records["review"]["lenses"]["completeness"]["proven"] == 1
  assert records["done"]["fix_rounds"] == 1


def test_unparsed_plan_is_passed_through(run):
  _, seen, session, records = run(["just do it carefully", NOCHECKS, "brief", CLEAN, CLEAN])
  assert seen[2]["user"].endswith("## Blueprint\njust do it carefully")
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
  _, seen, _, records = run([BP, NOCHECKS, "brief", CLEAN, CLEAN])
  planner, _, worker, *lenses = seen
  assert planner["mcp"].names == {"docs__get_page"}
  assert all(lens["mcp"].names == {"docs__get_page"} for lens in lenses)
  assert worker["mcp"].names == {"docs__get_page", "docs__edit_page"}
  assert "functions named <server>__<tool>" in worker["system"]
  assert (records["classify"]["mcp_tools"], records["classify"]["mcp_read_tools"]) == (2, 1)


def test_held_check_fails_twice_and_drives_the_fix(run):
  result, seen, session, records = run([BP, CHECK, "brief v1", CLEAN, CLEAN, "brief v2"], codes={RUN: [1, 1]})
  worker = seen[2]
  assert RUN in worker["user"] and "hard" in worker["user"]
  assert session.files["/tmp/pe-checks/settlement_limit.py"] == "assert False"
  assert "[critical] settlement_limit: FAILED: settlement 31 mm > 25 mm" in seen[-1]["user"]
  assert records["review"]["checks"] == {"written": 1, "passed": 0, "failed": 1, "flaky": 0, "broken": 0}
  assert records["checks"] == {"readable": True, "written": [{"name": "settlement_limit", "kind": "property", "hard": True}]}
  assert result == "brief v2"


def test_flaky_check_does_not_trigger_a_fix(run):
  result, _, _, records = run([BP, CHECK, "brief v1", CLEAN, CLEAN], codes={RUN: [1, 0]})
  assert records["review"]["checks"]["flaky"] == 1
  assert records["review"]["blocking"] == 0
  assert result == "brief v1"


def test_unreadable_tester_reply_is_recorded(run):
  result, _, _, records = run([BP, "no checks needed", "brief", CLEAN, CLEAN])
  assert records["checks"] == {"readable": False, "written": []}
  assert result == "brief"


def trust(monkeypatch):
  from engineer import calibration
  monkeypatch.setattr(calibration, "load", lambda: {"civil/low/claude-opus-5-5": {"skip_lenses": True}})


def test_calibrated_group_skips_lenses_when_held_checks_pass(run, monkeypatch):
  trust(monkeypatch)
  result, seen, _, records = run([BP, CHECK, "brief v1"], codes={RUN: [0]})
  assert result == "brief v1" and len(seen) == 3
  assert records["review"] == {"round": 1, "checks": {"written": 1, "passed": 1, "failed": 0, "flaky": 0, "broken": 0},
                               "skipped_lenses": True, "blocking": 0}
  assert records["classify"]["calibration"]["skip_lenses"]


def test_calibrated_group_still_reviews_without_checks(run, monkeypatch):
  trust(monkeypatch)
  _, seen, _, records = run([BP, NOCHECKS, "brief", CLEAN, CLEAN])
  assert len(seen) == 5 and "skipped_lenses" not in records["review"]


def test_lessons_reach_worker_and_lenses(run, monkeypatch):
  from engineer import lessons
  monkeypatch.setattr(lessons, "load", lambda: [{"id": "units", "text": "State units on every result.", "discipline": "civil"}])
  _, seen, _, records = run([BP, NOCHECKS, "brief", CLEAN, CLEAN])
  assert "## Lessons from earlier work\nMistakes" in seen[2]["user"]
  assert all("State units on every result." in lens["user"] for lens in seen[3:])
  assert records["classify"]["lessons"] == ["units"]


def failing_at(replies, seen, stage_index):
  """A scripted agent whose call number stage_index raises a model error the loop can't recover from."""
  calls = {"n": 0}

  async def agent(session, messages, tools, until, final=False, mcp=None, max_steps=None):
    calls["n"] += 1
    seen.append({"system": messages[0]["content"], "user": messages[-1]["content"], "tools": tools})
    if calls["n"] == stage_index:
      raise RuntimeError("400 invalid request")
    return replies.pop(0)

  return agent


def test_planner_failure_still_runs_the_worker(monkeypatch, capsys):
  seen = []
  monkeypatch.setattr(loop, "agent", failing_at([NOCHECKS, "brief", CLEAN, CLEAN], seen, 1))
  result = asyncio.run(harness.solve_full(FakeSession()))
  assert result == "brief"
  err = capsys.readouterr().err
  assert 'PE fault {"stage": "planner"' in err and "PE done" in err


def test_lens_failure_does_not_crash_the_task(monkeypatch, capsys):
  seen = []
  monkeypatch.setattr(loop, "agent", failing_at([BP, NOCHECKS, "brief", CLEAN], seen, 4))
  result = asyncio.run(harness.solve_full(FakeSession()))
  assert result == "brief"
  assert 'PE fault {"stage": "review"' in capsys.readouterr().err


def test_spent_budget_skips_lenses_but_fixes_failed_checks(run, monkeypatch):
  monkeypatch.setattr(harness, "REVIEW_BUDGET_SHARE", 0.0)
  result, seen, _, records = run([BP, CHECK, "brief v1", "brief v2"], codes={RUN: [1, 1]})
  assert result == "brief v2" and len(seen) == 4
  assert records["review"]["skipped_lenses"] == "budget"
  assert "settlement_limit" in seen[-1]["user"]
