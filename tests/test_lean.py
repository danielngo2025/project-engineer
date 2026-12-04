import asyncio
import json

import pytest

import harness
from engineer import lean
from engineer import loop
from tests.test_solve import FakeSession, scripted


@pytest.fixture
def run(monkeypatch, capsys):
  def go(replies):
    seen = []
    monkeypatch.setattr(loop, "agent", scripted(list(replies), seen))
    result = asyncio.run(harness.solve(FakeSession()))
    records = {}
    for line in capsys.readouterr().err.splitlines():
      if line.startswith("PE "):
        _, kind, data = line.split(" ", 2)
        records.setdefault(kind, []).append(json.loads(data))
    return result, seen, records

  return go


def test_pass_ends_after_one_verify(run):
  result, seen, records = run(["plan", "brief", "PASS"])
  assert result == "brief" and len(seen) == 3
  assert "## Plan\nplan" in seen[1]["user"] and "hard rule" in seen[1]["system"]
  assert seen[2]["tools"] == loop.READ_ONLY and "brief" in seen[2]["user"]
  assert records["review"] == [{"round": 1, "verdict": "pass"}]
  assert records["classify"][0]["pipeline"] == "lean" and records["done"][0]["fix_rounds"] == 0


def test_gaps_go_back_to_the_worker(run):
  result, seen, records = run(["plan", "brief v1", "1. clearance 20 mm < 25 mm", "brief v2", "PASS"])
  assert result == "brief v2" and len(seen) == 5
  assert "clearance 20 mm" in seen[3]["user"] and seen[3]["tools"] == loop.TOOLS
  assert records["done"][0]["fix_rounds"] == 1


def test_fix_rounds_are_capped(run):
  replies = ["plan", "v1", "1. gap", "v2", "1. gap", "v3"]
  result, seen, records = run(replies)
  assert result == "v3" and len(seen) == 6 and records["done"][0]["fix_rounds"] == lean.MAX_FIX_ROUNDS


def test_spent_budget_skips_verify(run, monkeypatch):
  monkeypatch.setattr(loop, "calls_used", lambda session: loop.CALL_BUDGET)
  result, seen, records = run(["plan", "brief"])
  assert result == "brief" and len(seen) == 2 and "review" not in records


def test_planner_failure_still_runs_the_worker(monkeypatch, capsys):
  replies = ["brief", "PASS"]

  async def agent(session, messages, tools, until, final=False, mcp=None, max_steps=None):
    if "You plan" in messages[0]["content"]:
      raise RuntimeError("400 invalid request")
    return replies.pop(0)

  monkeypatch.setattr(loop, "agent", agent)
  assert asyncio.run(harness.solve(FakeSession())) == "brief"
  assert 'PE fault {"stage": "planner"' in capsys.readouterr().err
