"""Applies the committed calibration table (written by experiments/calibrate.py) at the start of a task.

The table holds per-group decisions only (discipline / tier / model), never anything about a single task.
Without a table, or for a group it doesn't list, nothing changes.
"""

import dataclasses
import json
import pathlib

from engineer import classify

PATH = pathlib.Path(__file__).with_name("calibration.json")
TIERS = ("low", "medium", "high")


@dataclasses.dataclass(frozen=True)
class Policy:
  group: str = ""
  skip_lenses: bool = False  # all held checks passed: the record says lenses rarely change the outcome
  raised: bool = False


def load(path=PATH):
  try:
    data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
  except (OSError, ValueError):
    return {}
  return data.get("groups") if isinstance(data.get("groups"), dict) else {}


def adjust(kind, model, groups):
  """Returns the classification with any tier raise applied, and the group's policy."""
  group = f"{kind.discipline}/{kind.base_tier}/{model}"
  entry = groups.get(group) if isinstance(groups.get(group), dict) else {}
  raised = bool(entry.get("raise_tier")) and kind.tier != TIERS[-1]
  if raised:
    tier = TIERS[TIERS.index(kind.tier) + 1]
    kind = dataclasses.replace(
        kind, tier=tier, budget=classify.BUDGETS[tier], reasons=kind.reasons + ("calibration: predictions ran high",)
    )
  return kind, Policy(group=group, skip_lenses=bool(entry.get("skip_lenses")), raised=raised)
