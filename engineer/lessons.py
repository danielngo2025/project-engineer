"""Lessons: general engineering rules learned from dev-run failures, applied only after a held-out replay.

experiments/lessons.py accepts a lesson into lessons.json; the harness reads only that file.
"""

import json
import pathlib

PATH = pathlib.Path(__file__).with_name("lessons.json")
MAX_LESSONS = 8  # per task, so lessons can't crowd out the blueprint


def load(path=PATH):
  try:
    data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
  except (OSError, ValueError):
    return []
  return [x for x in data.get("lessons") or [] if isinstance(x, dict) and x.get("id") and x.get("text")]


def pick(lessons, discipline):
  """Lessons for this discipline first, then ones for any discipline."""
  own = [x for x in lessons if x.get("discipline") == discipline]
  general = [x for x in lessons if x.get("discipline", "any") == "any"]
  return (own + general)[:MAX_LESSONS]


def section(chosen):
  if not chosen:
    return ""
  lines = "\n".join(f"- {x['text']}" for x in chosen)
  return f"\n\n## Lessons from earlier work\nMistakes that cost score before; check each where it applies.\n{lines}"
