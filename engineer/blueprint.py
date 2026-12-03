"""The per-task blueprint: written once by the planner, frozen, and checked against by later steps."""

import dataclasses
import json
import re

PROMPT = """You plan an engineering task that another engineer will carry out in a Linux container with no internet \
access. Inspect the task's files with your tools (bash starts in {workdir}), but do not create or change any file.

Then reply with only a JSON object, the blueprint, with these keys:
- "outcome": list of strings, the "done when" checklist: every deliverable and every clause the task asks for.
- "how_it_works": list of strings, the calculation or design chain: source inputs (file and page or cell) to \
method to outputs.
- "produces": list of objects {{"path", "format", "contents"}}, one per deliverable file, at the exact path the \
task asks for.
- "failure_modes": list of strings, ranked: how this work is most likely to be wrong. Put hard safety and \
feasibility constraints first: breaking one caps the score, so reach a feasible design before optimising.
- "checks": list of strings, concrete checks that prove the deliverables right, each one runnable as code or a \
precise inspection.
- "predictions": object {{"score": 0 to 1, your expected grade; "hardest": the step most likely to fail}}.
- "unknowns": list of strings, facts the files don't settle; each becomes a stated assumption.

For a short task, keep each list to the few items that matter."""

KEYS = ("outcome", "how_it_works", "produces", "failure_modes", "checks", "predictions", "unknowns")
FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.S)


@dataclasses.dataclass
class Blueprint:
  outcome: list = dataclasses.field(default_factory=list)
  how_it_works: list = dataclasses.field(default_factory=list)
  produces: list = dataclasses.field(default_factory=list)
  failure_modes: list = dataclasses.field(default_factory=list)
  checks: list = dataclasses.field(default_factory=list)
  predictions: dict = dataclasses.field(default_factory=dict)
  unknowns: list = dataclasses.field(default_factory=list)
  parsed: bool = True
  raw: str = ""  # the planner's reply when it wasn't a usable blueprint

  def to_json(self):
    return dataclasses.asdict(self)


def json_object(text):
  """The first JSON object in a model reply: fenced, or between the outermost braces."""
  for candidate in [m.group(1) for m in FENCE.finditer(text)] + [text[text.find("{"): text.rfind("}") + 1]]:
    try:
      value = json.loads(candidate)
    except ValueError:
      continue
    if isinstance(value, dict):
      return value
  return None


def _strings(value):
  items = value if isinstance(value, list) else [value] if value else []
  return [i if isinstance(i, str) else json.dumps(i) for i in items]


def parse(text):
  """Reads the planner's reply; falls back to the raw text so the run behaves like plan-verify."""
  data = json_object(text or "")
  if not data or not any(k in data for k in KEYS):
    return Blueprint(parsed=False, raw=text or "")
  produces = [p for p in data.get("produces") or [] if isinstance(p, dict) and p.get("path")]
  predictions = data.get("predictions") if isinstance(data.get("predictions"), dict) else {}
  try:
    score = min(1.0, max(0.0, float(predictions.get("score"))))
  except (TypeError, ValueError):
    score = None
  return Blueprint(
      outcome=_strings(data.get("outcome")),
      how_it_works=_strings(data.get("how_it_works")),
      produces=produces,
      failure_modes=_strings(data.get("failure_modes")),
      checks=_strings(data.get("checks")),
      predictions={"score": score, "hardest": str(predictions.get("hardest") or "")},
      unknowns=_strings(data.get("unknowns")),
  )


def render(bp):
  """The blueprint as the worker and verifier read it."""
  if not bp.parsed:
    return bp.raw

  def items(title, values):
    return f"### {title}\n" + "\n".join(f"{n}. {v}" for n, v in enumerate(values, 1)) if values else ""

  files = [f"`{p['path']}` ({p.get('format', '?')}): {p.get('contents', '')}" for p in bp.produces]
  parts = [
      items("Done when", bp.outcome),
      items("How it works", bp.how_it_works),
      items("Deliverable files", files),
      items("How it can fail (hard constraints first)", bp.failure_modes),
      items("Checks that prove it", bp.checks),
      items("Unknowns: state each as an assumption", bp.unknowns),
  ]
  return "\n\n".join(p for p in parts if p)
