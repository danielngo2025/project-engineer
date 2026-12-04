"""Executable checks: written from the blueprint before the work starts, held by the harness, run after each round.

The harness keeps each script and writes it again before every run, so the worker can't weaken a check by editing
it. A failing check runs a second time before it counts, so one flaky run can't send the worker into a rewrite.
"""

import dataclasses
import re

from engineer import blueprint
from engineer import loop
from engineer import review

DIR = "/tmp/pe-checks"
LIMIT = {"low": 4, "medium": 6, "high": 8}
SCRIPT_CHARS = 8000
RUNNER = """import runpy, sys
try:
    runpy.run_path(sys.argv[1], run_name="__main__")
except SystemExit as e:
    raise
except AssertionError as e:
    print("FAILED:", e)
    sys.exit(1)
except Exception as e:
    print("BROKEN:", type(e).__name__, e)
    sys.exit(2)
"""
PROMPT = """You write checks for an engineering task before another engineer does the work in a Linux container \
(bash starts in {workdir}). Read the task, its blueprint and the project files with your tools; do not create or \
change any file.

Reply with only a JSON object {{"checks": [...]}}, each check an object with:
- "name": short snake_case name.
- "kind": "property" (an invariant the result must satisfy: balances, limits, clearances, units, counts), \
"differential" (recompute a key result a second, independent way from the inputs and compare within a stated \
tolerance) or "format" (the deliverable opens and holds the parts the task names).
- "hard": true when it guards a hard safety or feasibility limit or a required deliverable.
- "script": a self-contained python3 script that reads the deliverables at their exact paths and uses assert (with \
a message giving expected and actual) for each condition. First assert that each file it reads exists. Use only the \
standard library unless the files show a package is installed. It must not change any file.
Make each check at least as strict as the task's own rules: the exact limits, units and tolerances it states, \
and the full size of each element (including insulation, clearances and fittings), never centrelines or simplified \
shapes. A check that passes on a wrong deliverable is worse than none.
Write at most {limit} checks, the ones most likely to catch a wrong deliverable."""
NAME = re.compile(r"[^a-z0-9_]+")


@dataclasses.dataclass
class Check:
  name: str
  kind: str
  hard: bool
  script: str

  @property
  def path(self):
    return f"{DIR}/{self.name}.py"

  @property
  def command(self):
    return f"python3 {DIR}/_run.py {self.path}"


def parse(reply, limit):
  """The tester's checks, or None when its reply holds no checks list."""
  data = blueprint.json_object(reply or "")
  if not isinstance(data, dict) or not isinstance(data.get("checks"), list):
    return None
  out, names = [], set()
  for c in data["checks"]:
    if not isinstance(c, dict) or not isinstance(c.get("script"), str) or not c["script"].strip():
      continue
    name = NAME.sub("_", str(c.get("name") or "check").lower()).strip("_")[:40] or "check"
    while name in names:
      name += "_2"
    names.add(name)
    kind = c.get("kind") if c.get("kind") in ("property", "differential", "format") else "property"
    out.append(Check(name, kind, bool(c.get("hard")), c["script"][:SCRIPT_CHARS]))
  return out[:limit]


async def write(session, kind, task, plan, until, view):
  """The tester's run: checks for this task, from the blueprint, before any work is done."""
  limit = LIMIT[kind.tier]
  messages = loop.conversation(PROMPT.replace("{limit}", str(limit)), session, f"## Task\n{task}\n\n## Blueprint\n{plan}")
  messages[0]["content"] += view.prompt
  reply = await loop.agent(session, messages, loop.READ_ONLY, until, mcp=view, max_steps=loop.STEPS["tester"])
  return parse(reply, limit)


async def install(session, checks):
  """Puts the checks in the task container so the worker can run them while it works."""
  if checks:
    await session.write_file(f"{DIR}/_run.py", RUNNER)
    for c in checks:
      await session.write_file(c.path, c.script)


def listing(checks):
  return "\n".join(f"- `{c.command}` ({c.kind}{', hard' if c.hard else ''})" for c in checks)


async def _once(session, check):
  await session.write_file(check.path, check.script)  # written fresh each run, whatever the worker did to it
  try:
    result = await session.exec(check.command, timeout_sec=120)
  except Exception:  # pylint: disable=broad-except
    return 2, "the check could not run"
  if result.get("timed_out"):
    return 2, "timed out"
  return result.get("exit_code"), (result.get("output") or "")[-1500:]


async def run(session, checks):
  """Runs every check; returns findings for the ones that failed twice, and counts for the ledger."""
  counts = {"written": len(checks), "passed": 0, "failed": 0, "flaky": 0, "broken": 0}
  if not checks:
    return [], counts
  await session.write_file(f"{DIR}/_run.py", RUNNER)
  findings = []
  for c in checks:
    code, output = await _once(session, c)
    if code == 1:
      again, output = await _once(session, c)
      if again != 1:
        counts["flaky" if again == 0 else "broken"] += 1
        continue
    if code == 0:
      counts["passed"] += 1
    elif code == 1:
      counts["failed"] += 1
      findings.append(review.Finding(
          lens=f"check:{c.kind}",
          severity="critical" if c.hard else "medium",
          where=c.name,
          claim=output.strip().splitlines()[-1] if output.strip() else f"check {c.name} failed",
          command=c.command,
          status="proven",
      ))
    else:
      counts["broken"] += 1  # python missing, a package missing, or a bug in the check: no verdict
  return findings, counts
