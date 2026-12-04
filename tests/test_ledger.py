import json

from experiments import ledger

DEV_SET = """tasks:
- id: memo-task
  title: A memo
  domain: Civil engineering
- id: route-task
  domain: Mechanical engineering
"""


def make_run(tmp_path, name, scores):
  run = tmp_path / name
  trial = run / "attempt1" / "jobs" / "dev" / "memo-task__x"
  (trial / "agent").mkdir(parents=True)
  (trial / "agent" / "serve.log").write_text(
      "noise\n"
      'PE classify {"tier": "medium", "base_tier": "low", "discipline": "civil"}\n'
      'PE blueprint {"predictions": {"score": 0.5}, "parsed": true}\n'
      'PE review {"round": 1, "checks": {"written": 2, "passed": 2}, "blocking": 1, "lenses": {"calculation": {"raised": 2, "proven": 1}}}\n'
      'PE review {"round": 2, "lenses": {"calculation": {"raised": 1, "dropped": 1}}}\n'
      'PE done {"fix_rounds": 1}\n'
  )
  tasks = [
      {"id": "memo-task", "score": scores[0], "measured": True, "trial": "attempt1/jobs/dev/memo-task__x",
       "tokens": {"input": 100, "output": 10}},
      {"id": "route-task", "score": scores[1], "measured": True, "trial": ""},
  ]
  (run / "results.json").write_text(json.dumps({"model": "claude-opus-5-5", "tasks": tasks}))
  return run


def test_rows_join_results_and_harness_lines(tmp_path):
  dev = tmp_path / "dev_set.yaml"
  dev.write_text(DEV_SET)
  memo, route = ledger.rows(make_run(tmp_path, "r1", [0.7, 0.2]), "A", dev)
  assert memo["discipline"] == "civil" and route["discipline"] == "mechanical"
  assert (memo["tier"], memo["predicted"], memo["fix_rounds"]) == ("medium", 0.5, 1)
  assert (memo["classified"], memo["base_tier"], memo["checks_clean"], memo["first_blocking"]) == ("civil", "low", True, 1)
  assert memo["lenses_ran"] and not route["checks_clean"]
  assert memo["blueprint_parsed"] and not route["blueprint_parsed"]
  assert route["predicted"] is None
  assert memo["lenses"] == {"calculation": {"raised": 3, "proven": 1, "dropped": 1}}


def test_summary_reports_spread_and_prediction_error(tmp_path):
  records = list(ledger.rows(make_run(tmp_path, "r1", [0.7, 0.2]), "A"))
  records += list(ledger.rows(make_run(tmp_path, "r2", [0.5, 0.2]), "A"))
  s = ledger.summary(records)["A"]
  assert s["mean"] == 0.4
  assert s["run_spread"] == 0.1
  assert s["task_spread_mean"] == 0.1
  assert s["prediction_rmse"] == 0.1414


def test_tasks_never_run_are_skipped(tmp_path):
  run = tmp_path / "r"
  run.mkdir()
  (run / "results.json").write_text(json.dumps({"model": "m", "tasks": [
      {"id": "a", "kind": "not run", "score": 0.0}, {"id": "b", "kind": "ok", "score": 0.5, "measured": True}]}))
  assert [r["task"] for r in ledger.rows(run, "X")] == ["b"]
