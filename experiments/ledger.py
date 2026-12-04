"""Run ledger: one row per task per eval run, from eval/run.py's results.json and the harness's PE lines.

  python experiments/ledger.py add <run dir> --label B --dev-set ../ple/eval/dev_set.yaml
  python experiments/ledger.py summary [--label B]
"""

import argparse
import collections
import json
import math
import pathlib
import re
import statistics

LEDGER = pathlib.Path(__file__).with_name("ledger.jsonl")
PRICES = {k: v for k, v in json.loads(pathlib.Path(__file__).with_name("prices.json").read_text()).items() if k[0] != "_"}
LINE = re.compile(r"PE (classify|blueprint|review|done|fault) (\{.*\})\s*$")


def domains(dev_set):
  """Task id to discipline, read from dev_set.yaml without a YAML dependency."""
  out, current = {}, None
  for line in pathlib.Path(dev_set).read_text(encoding="utf-8").splitlines():
    if m := re.match(r"\s*- id:\s*(\S+)", line):
      current = m.group(1)
    elif current and (m := re.match(r"\s*domain:\s*(.+)", line)):
      out[current] = m.group(1).strip().split()[0].lower()
  return out


def harness_lines(trial_dir):
  """The PE records the harness printed to serve.log in one trial."""
  found = collections.defaultdict(list)
  log = trial_dir / "agent" / "serve.log"
  if log.is_file():
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
      if m := LINE.search(line):
        try:
          found[m.group(1)].append(json.loads(m.group(2)))
        except ValueError:
          pass
  return found


def rows(run_dir, label, dev_set=None):
  run_dir = pathlib.Path(run_dir)
  results = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
  disc = domains(dev_set) if dev_set else {}
  for t in results["tasks"]:
    if t.get("kind") == "not run":
      continue  # a stopped run's unstarted tasks are no evidence either way
    pe = harness_lines(run_dir / t["trial"]) if t.get("trial") else {}
    bp = (pe.get("blueprint") or [{}])[-1]
    cl = (pe.get("classify") or [{}])[-1]
    first = (pe.get("review") or [{}])[0]
    checks = first.get("checks") or {}
    tokens = t.get("tokens") or {}
    yield {
        "label": label,
        "run": run_dir.name,
        "model": results.get("model"),
        "task": t["id"],
        "discipline": disc.get(t["id"], "unknown"),
        "measured": t.get("measured", False),
        "kind": t.get("kind"),
        "status": t.get("status"),
        "score": t.get("score", 0.0),
        "seconds": t.get("seconds"),
        "input_tokens": tokens.get("input"),
        "output_tokens": tokens.get("output"),
        "cache_tokens": tokens.get("cache"),
        "cost": cost(results.get("model"), tokens),
        "tier": cl.get("tier"),
        # what the harness saw at run time, so a calibration table can be looked up during a task
        "classified": cl.get("discipline"),
        "base_tier": cl.get("base_tier") or cl.get("tier"),
        "lessons": cl.get("lessons") or [],
        # round 1's held checks were written and all passed: the point where calibration may skip the lenses
        "checks_clean": checks.get("written", 0) > 0 and checks.get("passed") == checks.get("written"),
        "lenses_ran": bool(first) and not first.get("skipped_lenses"),
        "first_blocking": first.get("blocking"),
        "predicted": (bp.get("predictions") or {}).get("score"),
        "blueprint_parsed": bool(bp.get("parsed")),
        "fix_rounds": (pe.get("done") or [{}])[-1].get("fix_rounds"),
        "faults": [f.get("stage") for f in pe.get("fault") or []],
        # per lens over every review round: raised, proven, unrefuted, dropped
        "lenses": lens_totals(pe.get("review") or []),
    }


def cost(model, tokens):
  """Model cost in USD from the price table, or None when the model or its token counts are unknown."""
  price = PRICES.get((model or "").split("/")[-1])
  if not price or not tokens or tokens.get("output") is None:
    return None
  cached = tokens.get("cache") or 0
  fresh = max((tokens.get("input") or 0) - cached, 0)
  return round((fresh * price["input"] + cached * price["cache"] + tokens["output"] * price["output"]) / 1e6, 4)


def lens_totals(reviews):
  out = {}
  for r in reviews:
    for lens, counts in (r.get("lenses") or {}).items():
      row = out.setdefault(lens, collections.Counter())
      row.update(counts)
  return {k: dict(v) for k, v in out.items()}


def load(label=None):
  if not LEDGER.is_file():
    return []
  out = [json.loads(line) for line in LEDGER.read_text(encoding="utf-8").splitlines() if line.strip()]
  return [r for r in out if label is None or r["label"] == label]


def summary(records):
  """Mean score per run, per discipline, run-to-run spread and prediction error, per label."""
  by_label = collections.defaultdict(list)
  for r in records:
    by_label[r["label"]].append(r)
  report = {}
  for label, rs in sorted(by_label.items()):
    runs = collections.defaultdict(list)
    for r in rs:
      runs[r["run"]].append(r["score"])
    means = {run: statistics.fmean(s) for run, s in runs.items()}
    per_task = collections.defaultdict(list)
    for r in rs:
      per_task[r["task"]].append(r["score"])
    spreads = [max(s) - min(s) for s in per_task.values() if len(s) > 1]
    disciplines = collections.defaultdict(list)
    for r in rs:
      disciplines[r["discipline"]].append(r["score"])
    pairs = [(r["predicted"], r["score"]) for r in rs if r["predicted"] is not None and r["measured"]]
    report[label] = {
        "runs": {k: round(v, 4) for k, v in means.items()},
        "mean": round(statistics.fmean(means.values()), 4),
        # spread of run means; a step's gain smaller than this is noise
        "run_spread": round(max(means.values()) - min(means.values()), 4) if len(means) > 1 else None,
        "task_spread_mean": round(statistics.fmean(spreads), 4) if spreads else None,
        "by_discipline": {k: round(statistics.fmean(v), 4) for k, v in sorted(disciplines.items())},
        "prediction_rmse": round(math.sqrt(statistics.fmean((p - s) ** 2 for p, s in pairs)), 4) if pairs else None,
        "tokens_out": sum(r["output_tokens"] or 0 for r in rs),
        "cost_per_task": round(statistics.fmean(costs), 4) if (costs := [r["cost"] for r in rs if r.get("cost") is not None]) else None,
    }
  return report


def main():
  ap = argparse.ArgumentParser()
  sub = ap.add_subparsers(dest="cmd", required=True)
  add = sub.add_parser("add")
  add.add_argument("run_dir")
  add.add_argument("--label", required=True)
  add.add_argument("--dev-set")
  show = sub.add_parser("summary")
  show.add_argument("--label")
  a = ap.parse_args()
  if a.cmd == "add":
    run = pathlib.Path(a.run_dir).name
    if any(r["run"] == run for r in load()):
      raise SystemExit(f"{run} is already in the ledger")
    new = list(rows(a.run_dir, a.label, a.dev_set))
    with LEDGER.open("a", encoding="utf-8") as f:
      f.writelines(json.dumps(r) + "\n" for r in new)
    print(f"added {len(new)} rows from {run} as {a.label}")
  else:
    print(json.dumps(summary(load(a.label)), indent=2))


if __name__ == "__main__":
  main()
