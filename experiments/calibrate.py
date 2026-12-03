"""Calibration: grade the harness's own predictions against dev scores and write engineer/calibration.json.

  python experiments/calibrate.py --label E --label F            # print the table
  python experiments/calibrate.py --label E --label F --write    # write it for review; commit it to apply

Groups are what the harness sees at run time: classified discipline / base tier / model. Two decisions per group,
as FlowControl decides tiers and auto-approve from a track record:
- raise_tier: the blueprint's predicted score runs high, so the group gets one tier more budget.
- skip_lenses: when round 1's held checks all passed, the lenses rarely mattered: a bad outcome is a low score or
  a lens proving a gap anyway. Needs the Wilson upper bound on that rate at or under the limit, so a small sample
  can't look safe by luck.
"""

import argparse
import collections
import datetime
import json
import math
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from experiments import ledger  # pylint: disable=g-import-not-at-top

TABLE = pathlib.Path(__file__).resolve().parents[1] / "engineer" / "calibration.json"
RULE = {
    "bad_below": 0.5,  # a task scoring under this is a bad outcome
    "max_bad_upper": 0.2,  # skip_lenses needs the Wilson 95% upper bound of the bad rate at or under this
    "overpredict": 0.15,  # raise_tier when predictions exceed scores by more than this on average
    "min_predictions": 3,
}


def wilson(bad, n, z=1.96):
  if n == 0:
    return 0.0, 1.0
  p = bad / n
  centre = (p + z * z / (2 * n)) / (1 + z * z / n)
  half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
  return max(0.0, centre - half), min(1.0, centre + half)


def key(row):
  return f"{row.get('classified') or 'unknown'}/{row.get('base_tier') or 'unknown'}/{row.get('model') or 'unknown'}"


def table(rows, rule=RULE):
  groups = collections.defaultdict(list)
  for r in rows:
    if r.get("measured"):
      groups[key(r)].append(r)
  out = {}
  for k, rs in sorted(groups.items()):
    pairs = [(r["predicted"], r["score"]) for r in rs if r.get("predicted") is not None]
    bias = statistics.fmean(p - s for p, s in pairs) if pairs else None
    done = [r for r in rs if r.get("checks_clean") and r.get("lenses_ran")]
    bad = sum(r["score"] < rule["bad_below"] or (r.get("first_blocking") or 0) > 0 for r in done)
    low, high = wilson(bad, len(done))
    out[k] = {
        "tasks": len(rs),
        "mean_score": round(statistics.fmean(r["score"] for r in rs), 4),
        "prediction_bias": None if bias is None else round(bias, 4),
        "checks_clean": len(done),
        "bad_when_clean": bad,
        "bad_rate_bounds": [round(low, 4), round(high, 4)],
        "raise_tier": len(pairs) >= rule["min_predictions"] and bias > rule["overpredict"],
        "skip_lenses": bool(done) and high <= rule["max_bad_upper"],
    }
  return {"generated": datetime.date.today().isoformat(), "rule": rule, "groups": out}


def main():
  ap = argparse.ArgumentParser()
  ap.add_argument("--label", action="append", required=True, help="ledger labels to learn from (repeatable)")
  ap.add_argument("--write", action="store_true", help=f"write {TABLE.name} instead of printing")
  a = ap.parse_args()
  rows = [r for label in a.label for r in ledger.load(label)]
  result = table(rows)
  text = json.dumps(result, indent=2) + "\n"
  if a.write:
    TABLE.write_text(text, encoding="utf-8")
    print(f"wrote {TABLE} from {len(rows)} rows; review the diff, then commit it to apply")
  else:
    print(text, end="")


if __name__ == "__main__":
  main()
