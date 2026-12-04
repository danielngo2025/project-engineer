"""Review lenses: parallel read-only reviewers, a merge step, and a proof gate before anything is fixed.

A finding counts only with proof: a bash check that exits 1 while the defect is there, or a claim that a
separate refuter tried and failed to disprove (the rule FlowControl's security agent uses).
"""

import asyncio
import dataclasses
import re

from engineer import blueprint
from engineer import loop

FOCUS = {
    "completeness": "every deliverable the task asks for exists at its exact path, and every 'done when' item and "
    "every clause of the task is met.",
    "deliverable": "each deliverable opens in its format (parse docx, xlsx, ifc, py, zip with code), holds the "
    "sections, sheets or fields the task names, and has no placeholder or unfinished text.",
    "calculation": "the key numbers: recompute them from the source inputs with code, a second way where possible, "
    "and check units, load combinations, factors and rounding.",
    "consistency": "values agree across all deliverables and with the project files: the same quantity has the same "
    "value and unit everywhere, references point to things that exist, and nothing contradicts the inputs.",
    "discipline": "the usual mistakes of this discipline, in the checklist below.",
}
CHECKLISTS = {
    "structural": [
        "Loads and combinations follow the governing code the project names, with its factors.",
        "Units are consistent (kN, kip, kPa, psf) and conversions are right.",
        "Every member or element the task names is checked, with its demand and capacity.",
    ],
    "civil": [
        "Soil and site parameters come from the project's records for the right location or layer.",
        "Settlement, bearing or drainage results state their method and inputs and meet the stated limits.",
        "Quantities and costs add up and use the project's units and unit prices.",
    ],
    "electrical": [
        "Voltage, current, power factor and phase are consistent in every calculation.",
        "Conductor sizes, ampacity and voltage drop meet the limits the project or code sets.",
        "Device counts and schedules match the drawings and specification.",
    ],
    "mechanical": [
        "Flows, temperatures and capacities balance (energy and mass) with consistent units.",
        "Routed elements keep the stated clearances and do not clash.",
        "Equipment selections meet the duty and the life-cycle or cost basis the task asks for.",
    ],
}
LENSES_BY_TIER = {
    "low": ("completeness", "deliverable"),
    "medium": ("completeness", "deliverable", "calculation"),
    "high": ("completeness", "deliverable", "calculation", "consistency", "discipline"),
}
LENS = """You review an engineer's work in a Linux container, for one aspect only: {focus} Use your tools \
(bash starts in {workdir}) to verify; do not create or change any file.

Reply with only a JSON object {{"findings": [...]}}, an empty list if the aspect holds. Each finding has:
- "severity": "critical" when a required deliverable is missing or unreadable or a hard safety or feasibility \
limit is broken; "medium" when a requirement or a number is wrong; "low" for clarity or format.
- "where": the file and the place in it.
- "claim": what is wrong, specifically, with the expected and the actual value.
- "proof": {{"command": "a bash command that exits 1 while the defect is there and 0 once fixed, changing \
nothing"}} when one can show it, else {{"inspection": "the exact text, cell or value you saw"}}.
Report only what you checked yourself."""
REFUTE = """You check another reviewer's claims about an engineer's work in a Linux container (bash starts in \
{workdir}); do not create or change any file. For each numbered claim, try to show it is wrong by inspecting the \
files. Reply with only a JSON object {{"refuted": [numbers of the claims you disproved], "notes": {{"<number>": \
"why"}}}}."""
SEVERITIES = ("critical", "medium", "low")
# Proof commands must not change deliverables; these shapes are refused and the finding goes to the refuter.
WRITES = re.compile(r"\b(rm|mv|cp|tee|truncate|dd|chmod|touch)\b|sed\s+-i|>>|>\s*['\"]?(/|\./|~)")
MAX_PARALLEL = 3  # lenses at once, within the evaluator's 8 concurrent requests


@dataclasses.dataclass
class Finding:
  lens: str
  severity: str
  where: str
  claim: str
  command: str = ""
  inspection: str = ""
  status: str = "raised"  # proven (check failed), unrefuted, dropped

  def key(self):
    words = re.sub(r"[^a-z0-9]+", " ", f"{self.where} {self.claim}".lower()).split()
    return " ".join(words[:14])


def lenses_for(tier, discipline):
  names = LENSES_BY_TIER[tier]
  return tuple(n for n in names if n != "discipline" or discipline in CHECKLISTS)


def lens_prompt(name, discipline):
  focus = FOCUS[name]
  if name == "discipline":
    focus += "\n" + "\n".join(f"{n}. {item}" for n, item in enumerate(CHECKLISTS[discipline], 1))
  return LENS.replace("{focus}", focus)


def parse(lens, reply):
  """The lens's findings, or None when its reply holds no findings object."""
  data = blueprint.json_object(reply or "")
  if not isinstance(data, dict) or not isinstance(data.get("findings"), list):
    return None
  out = []
  for f in data["findings"]:
    if not isinstance(f, dict) or not f.get("claim"):
      continue
    proof = f.get("proof") if isinstance(f.get("proof"), dict) else {}
    out.append(Finding(
        lens=lens,
        severity=f.get("severity") if f.get("severity") in SEVERITIES else "medium",
        where=str(f.get("where") or ""),
        claim=str(f["claim"]),
        command=str(proof.get("command") or ""),
        inspection=str(proof.get("inspection") or ""),
    ))
  return out


def merge(findings):
  """One finding per defect: the most severe wording wins, the lenses that raised it are joined."""
  best = {}
  for f in findings:
    k = f.key()
    if k not in best:
      best[k] = f
      continue
    kept = best[k]
    lenses = sorted(set(kept.lens.split("+")) | {f.lens})
    if SEVERITIES.index(f.severity) < SEVERITIES.index(kept.severity) or (f.command and not kept.command):
      best[k] = dataclasses.replace(f, command=f.command or kept.command)
    best[k].lens = "+".join(lenses)
  return list(best.values())


async def prove(session, findings):
  """Runs each proof command; exit 1 proves, exit 0 drops, anything else leaves the finding for the refuter."""
  for f in findings:
    if not f.command or WRITES.search(f.command):
      continue
    try:
      result = await session.exec(f.command, timeout_sec=120)
    except Exception:  # pylint: disable=broad-except
      continue
    if result.get("timed_out"):
      continue
    if result.get("exit_code") == 1:
      f.status = "proven"
    elif result.get("exit_code") == 0:
      f.status = "dropped"


async def refute(session, findings, until, view):
  """One read-only run tries to disprove the serious claims no command settled; the rest stand as unrefuted."""
  open_ = [f for f in findings if f.status == "raised" and f.severity != "low"]
  if not open_:
    return
  claims = "\n".join(
      f"{n}. [{f.severity}] {f.where}: {f.claim} (seen: {f.inspection or 'no evidence given'})"
      for n, f in enumerate(open_, 1)
  )
  messages = loop.conversation(REFUTE, session, f"## Claims\n{claims}")
  messages[0]["content"] += view.prompt
  reply = await loop.agent(session, messages, loop.READ_ONLY, until, mcp=view, max_steps=loop.STEPS["refuter"])
  data = blueprint.json_object(reply or "") or {}
  refuted = {n for n in data.get("refuted") or [] if isinstance(n, int)}
  for n, f in enumerate(open_, 1):
    f.status = "dropped" if n in refuted else "unrefuted"


async def review(session, kind, task, plan, brief, until, view):
  """Runs the tier's lenses, merges, proves; returns every finding and the lenses whose reply was unreadable."""
  names = lenses_for(kind.tier, kind.discipline)
  gate = asyncio.Semaphore(MAX_PARALLEL)
  context = f"## Task\n{task}\n\n## Blueprint\n{plan}\n\n## The engineer's brief\n{brief}"

  async def run(name):
    async with gate:
      messages = loop.conversation(lens_prompt(name, kind.discipline), session, context)
      messages[0]["content"] += view.prompt
      reply = await loop.agent(session, messages, loop.READ_ONLY, until, mcp=view, max_steps=loop.STEPS["lens"])
      return parse(name, reply)

  replies = dict(zip(names, await asyncio.gather(*(run(n) for n in names))))
  unread = sorted(n for n, found in replies.items() if found is None)
  merged = merge([f for found in replies.values() for f in found or []])
  await prove(session, merged)
  await refute(session, merged, until, view)
  return merged, unread


def blocking(findings):
  return [f for f in findings if f.status in ("proven", "unrefuted") and f.severity != "low"]


def fix_request(findings):
  """The worker's next message: proven gaps first, each with how to check the fix."""
  order = sorted(blocking(findings), key=lambda f: SEVERITIES.index(f.severity))
  lines = []
  for n, f in enumerate(order, 1):
    check = f"\n   Check: `{f.command}` must exit 0." if f.status == "proven" else ""
    lines.append(f"{n}. [{f.severity}] {f.where}: {f.claim}{check}")
  return "\n".join(lines)


def stats(findings):
  """Per-lens counts for the ledger: raised, proven, unrefuted, dropped."""
  out = {}
  for f in findings:
    for lens in f.lens.split("+"):
      row = out.setdefault(lens, {"raised": 0, "proven": 0, "unrefuted": 0, "dropped": 0})
      row["raised"] += 1
      if f.status in row:
        row[f.status] += 1
  return out
