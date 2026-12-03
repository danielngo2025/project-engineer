"""Lessons: learn from train-split failures, accept only what helps on held-out dev tasks.

  python experiments/lessons.py split --dev-set ../ple/eval/dev_set.yaml          # train and held-out task ids
  python experiments/lessons.py failures --label E --dev-set ...                  # train-split tasks to learn from
  python experiments/lessons.py check --dev-set ...                               # every lesson passes the guard
  python experiments/lessons.py replay --base E --with F1 --dev-set ... [--stamp ID]

A lesson is drafted from train-split failures only, added to engineer/lessons.json on a branch, and run on the
held-out tasks. It stays only if the held-out mean rises by more than the run-to-run noise and no discipline drops,
as FlowControl replays a lesson on other PRs before it counts.
"""

import argparse
import collections
import hashlib
import json
import pathlib
import re
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from engineer import lessons  # pylint: disable=g-import-not-at-top
from experiments import ledger  # pylint: disable=g-import-not-at-top

MIN_GAIN = 0.02  # used when a label has a single run, so its noise is unknown
MAX_DROP = 0.1  # largest fall in any discipline's held-out mean a lesson may cause
# Specific values (31.4, 2500) would carry one task's answer; code factors like 1.2 or 0.9 are fine.
SPECIFIC = re.compile(r"\d{3,}|\d+\.\d{2,}")


def held_out(task_id):
  return int(hashlib.sha256(task_id.encode()).hexdigest(), 16) % 3 == 0


def tasks(dev_set):
  """Task ids and titles from dev_set.yaml."""
  out, current = {}, None
  for line in pathlib.Path(dev_set).read_text(encoding="utf-8").splitlines():
    if m := re.match(r"\s*- id:\s*(\S+)", line):
      current = m.group(1)
      out[current] = ""
    elif current and (m := re.match(r"\s*title:\s*(.+)", line)):
      out[current] = m.group(1).strip()
  return out


def guard(text, known):
  """Why a lesson would break fair play (names a task or carries a specific value), or '' when it is general."""
  low = text.lower()
  for task_id, title in known.items():
    if task_id.lower() in low or task_id.replace("-", " ").lower() in low:
      return f"names task {task_id}"
    if title and title.lower() in low:
      return f"quotes the title of {task_id}"
  if m := SPECIFIC.search(text):
    return f"carries a specific value {m.group(0)}"
  return ""


def held_rows(label, known):
  return [r for r in ledger.load(label) if r["task"] in known and held_out(r["task"]) and r.get("measured")]


def noise(rows):
  runs = collections.defaultdict(list)
  for r in rows:
    runs[r["run"]].append(r["score"])
  means = [statistics.fmean(s) for s in runs.values()]
  return max(means) - min(means) if len(means) > 1 else MIN_GAIN


def compare(base, with_):
  """The held-out verdict for a lesson: base and with_ are ledger rows of the held-out tasks."""
  if not base or not with_:
    return {"accept": False, "why": "no held-out rows for one side"}
  gain = statistics.fmean(r["score"] for r in with_) - statistics.fmean(r["score"] for r in base)
  bar = max(noise(base), noise(with_), MIN_GAIN)

  def by_discipline(rows):
    d = collections.defaultdict(list)
    for r in rows:
      d[r["discipline"]].append(r["score"])
    return {k: statistics.fmean(v) for k, v in d.items()}

  before, after = by_discipline(base), by_discipline(with_)
  drops = {k: round(before[k] - after[k], 4) for k in before.keys() & after.keys() if before[k] - after[k] > MAX_DROP}
  verdict = {"gain": round(gain, 4), "noise": round(bar, 4), "drops": drops}
  if drops:
    return {**verdict, "accept": False, "why": f"a discipline dropped: {', '.join(sorted(drops))}"}
  if gain <= bar:
    return {**verdict, "accept": False, "why": "gain within noise"}
  return {**verdict, "accept": True, "why": "held-out gain above noise"}


def stamp(lesson_id, evidence, path=lessons.PATH):
  data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
  for x in data["lessons"]:
    if x["id"] == lesson_id:
      x["evidence"] = evidence
      pathlib.Path(path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
      return
  raise SystemExit(f"no lesson {lesson_id} in {path}")


def main():
  ap = argparse.ArgumentParser()
  sub = ap.add_subparsers(dest="cmd", required=True)
  for name in ("split", "failures", "check", "replay"):
    p = sub.add_parser(name)
    p.add_argument("--dev-set", required=True)
    if name == "failures":
      p.add_argument("--label", required=True)
      p.add_argument("--below", type=float, default=0.5)
    if name == "replay":
      p.add_argument("--base", required=True)
      p.add_argument("--with", dest="with_", required=True)
      p.add_argument("--stamp", help="lesson id to record the verdict on when accepted")
  a = ap.parse_args()
  known = tasks(a.dev_set)
  if a.cmd == "split":
    print("train:", ",".join(t for t in known if not held_out(t)))
    print("held-out:", ",".join(t for t in known if held_out(t)))
  elif a.cmd == "failures":
    for r in ledger.load(a.label):
      if r["task"] in known and not held_out(r["task"]) and r.get("measured") and r["score"] < a.below:
        print(json.dumps({k: r.get(k) for k in ("run", "task", "discipline", "score", "tier", "fix_rounds", "lenses")}))
  elif a.cmd == "check":
    bad = {x["id"]: why for x in lessons.load() if (why := guard(x["text"], known))}
    print(json.dumps(bad or "all lessons pass the guard", indent=2))
    sys.exit(1 if bad else 0)
  else:
    verdict = compare(held_rows(a.base, known), held_rows(a.with_, known))
    print(json.dumps(verdict, indent=2))
    if a.stamp and verdict["accept"]:
      stamp(a.stamp, {"base": a.base, "with": a.with_, **verdict})


if __name__ == "__main__":
  main()
