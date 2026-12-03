"""Rule-based task classifier: discipline, deliverables, tier and budget, with no model call.

Rules use general engineering vocabulary and file types only; never task names or ids (fair-play rule).
"""

import dataclasses
import re

DISCIPLINES = {
    "structural": (
        "structural", "seismic", "diaphragm", "shear wall", "beam", "column", "steel frame",
        "connection", "gravity load", "wind load", "engineer-of-record", "eor",
    ),
    "civil": (
        "civil", "settlement", "footing", "bearing capacity", "geotechnical", "grading", "drainage",
        "site layout", "campus", "aggregate pier", "earthwork", "estimate", "sequencing",
        "temporary works", "landscape",
    ),
    "electrical": (
        "electrical", "kv", "voltage", "cable", "conductor", "feeder", "interconnection",
        "switchgear", "panel", "circuit", "energization", "solar", "division 26", "transformer",
        "busway",
    ),
    "mechanical": (
        "mechanical", "hvac", "chilled", "condenser", "cooling", "piping", "pipe", "pump", "fire",
        "sprinkler", "flush", "heat rejection", "mep", "duct", "tank",
    ),
}

FORMATS = {
    ".docx": "word", ".doc": "word", ".xlsx": "spreadsheet", ".xls": "spreadsheet",
    ".csv": "table", ".ifc": "ifc", ".py": "code", ".pdf": "pdf", ".zip": "package",
    ".md": "text", ".txt": "text", ".json": "data", ".dxf": "cad", ".dwg": "cad",
}
WORDS = {
    "memo": "word", "report": "word", "workbook": "spreadsheet", "schedule": "spreadsheet",
    "specification": "word", "drawing": "cad", "ifc": "ifc", "model": "ifc",
}
# Deliverables whose correctness is geometric or executable get graded by strict checks.
STRICT = {"ifc", "cad", "code"}
PATH = re.compile(r"[\w./-]+(\.[A-Za-z0-9]{2,5})\b")


@dataclasses.dataclass(frozen=True)
class Budget:
  plan_share: float  # planner wraps up after this share of the task's time
  check_share: float  # worker wraps up when this share is left
  fix_rounds: int


# Medium matches the plan-verify sample, so step B changes budgets only where the tier says so.
BUDGETS = {
    "low": Budget(plan_share=0.08, check_share=0.2, fix_rounds=1),
    "medium": Budget(plan_share=0.1, check_share=0.25, fix_rounds=2),
    "high": Budget(plan_share=0.12, check_share=0.3, fix_rounds=2),
}


@dataclasses.dataclass(frozen=True)
class Classification:
  discipline: str
  formats: tuple[str, ...]
  tier: str
  reasons: tuple[str, ...]
  budget: Budget
  base_tier: str = ""  # the rule's tier, before calibration raises it

  def to_json(self):
    return dataclasses.asdict(self)


def discipline_of(text):
  low = text.lower()
  hits = {
      name: sum(len(re.findall(rf"\b{re.escape(w)}\b", low)) for w in words)
      for name, words in DISCIPLINES.items()
  }
  best = max(hits, key=hits.get)
  return best if hits[best] else "unknown"


def formats_of(instruction):
  found = {FORMATS[m.group(1).lower()] for m in PATH.finditer(instruction) if m.group(1).lower() in FORMATS}
  low = instruction.lower()
  found |= {kind for word, kind in WORDS.items() if re.search(rf"\b{word}s?\b", low)}
  return tuple(sorted(found))


def classify(instruction, files=(), has_mcp=False):
  """Classifies a task from its instruction, its file list and whether it serves MCP tools."""
  formats = formats_of(instruction)
  reasons = []
  if strict := sorted(STRICT & set(formats)):
    reasons.append(f"strict deliverables: {', '.join(strict)}")
  if len(formats) >= 3:
    reasons.append(f"{len(formats)} deliverable formats")
  if len(files) > 40:
    reasons.append(f"{len(files)} project files")
  if has_mcp:
    reasons.append("project apps over MCP")
  points = 2 * bool(strict) + sum(1 for r in reasons if not r.startswith("strict"))
  tier = "high" if points >= 3 else "medium" if points >= 1 else "low"
  return Classification(
      discipline=discipline_of(instruction),
      formats=formats,
      tier=tier,
      reasons=tuple(reasons),
      budget=BUDGETS[tier],
      base_tier=tier,
  )
