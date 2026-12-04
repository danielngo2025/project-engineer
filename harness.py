# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""The harness: classify, blueprint, write checks, work, review and fix, for each task the evaluator sends."""

import asyncio
import dataclasses
import json
import os
import sys

import taskbridge
from engineer import blueprint
from engineer import calibration
from engineer import checks
from engineer import classify
from engineer import lean
from engineer import lessons
from engineer import loop
from engineer import mcp
from engineer import review

WORKER = """You are an expert engineer working on a task in a Linux container with no internet access. Your tools \
act inside it, and bash starts in {workdir}. The task's blueprint follows it: a frozen plan with a "done when" \
checklist and the checks that prove the work. Follow it; where the files show it is wrong, do what is right and say \
so under Deviations. Compute with code, not by hand. Write each deliverable exactly where and in the format the task \
asks, then open it again to check it. When you are done, reply without calling a tool, with a brief a reviewer can \
check: Deliverables (each path and what it holds), Method and key results, Assumptions, Checks run and their \
results, Deviations from the blueprint, Known limits."""


# The tester wraps up after this share of the task's time, counted after the planner's.
TESTER_SHARE = 0.05
# Past this share of the call budget, a round runs the held checks but not the lenses
REVIEW_BUDGET_SHARE = 0.75
# "lean" (plan, work, verify) or "full" (blueprint, held checks, lenses)
PIPELINE = "lean"
# Files beyond this many are counted, not listed: the classifier only needs the count.
INVENTORY_CAP = 2000


def record(kind, data):
  """Writes a ledger line to serve.log; experiments/ledger.py reads these back."""
  print(f"PE {kind} {json.dumps(data, default=str)}", file=sys.stderr, flush=True)


async def soft(session, stage, step, fallback):
  """Awaits a stage; a failure is logged and recorded, and the task goes on with the fallback instead of crashing."""
  try:
    return await step
  except asyncio.CancelledError:
    raise
  except Exception as exc:  # pylint: disable=broad-except
    record("fault", {"stage": stage, "error": f"{type(exc).__name__}: {str(exc)[:300]}"})
    await session.log(f"{stage} failed ({type(exc).__name__}); going on without it")
    return fallback


async def inventory(session):
  """Lists the task's files under workdir, or nothing when workdir is the container root."""
  if session.workdir in ("", "/"):
    return []
  try:
    result = await session.exec(
        f"find . -type f -not -path '*/.git/*' 2>/dev/null | head -n {INVENTORY_CAP}", timeout_sec=60
    )
  except taskbridge.TaskError:
    return []
  return [line for line in result.get("output", "").splitlines() if line.strip()]


def conversation(system, session, prompt, view):
  messages = loop.conversation(system, session, prompt)
  messages[0]["content"] += view.prompt  # appended after formatting: tool names may hold braces
  return messages


async def solve(session):
  if PIPELINE == "lean":
    return await lean.solve(session, soft, await inventory(session))
  return await solve_full(session)


async def solve_full(session):
  total = session.time_left()

  def until(share):
    return 0 if total is None else total * share

  def time_for(wrap_up):
    left = session.time_left()
    return left is None or left - wrap_up >= loop.MIN_STEP_SEC

  task = session.instruction
  kind = classify.classify(task, await inventory(session), bool(session.mcp_servers))
  kind, policy = calibration.adjust(kind, os.environ.get("MODEL_NAME", ""), calibration.load())
  budget = kind.budget
  catalog = await soft(session, "mcp", mcp.Catalog.connect(session), mcp.Catalog())
  reader = catalog.view(read_only=True, base_tools=len(loop.READ_ONLY))
  writer = catalog.view(read_only=False, base_tools=len(loop.TOOLS))
  chosen = lessons.pick(lessons.load(), kind.discipline)
  learned = lessons.section(chosen)
  record("classify", {
      **kind.to_json(), "mcp_tools": len(catalog.entries), "mcp_read_tools": len(reader.entries),
      "calibration": dataclasses.asdict(policy), "lessons": [x["id"] for x in chosen],
  })
  await session.log(f"classify: {kind.discipline}, {kind.tier} ({'; '.join(kind.reasons) or 'no reasons'})")

  hint = f"{task}\n\n## Rule-based classification (may be wrong)\n{json.dumps(kind.to_json())}"
  reply = await soft(session, "planner", loop.agent(
      session,
      conversation(blueprint.PROMPT, session, hint, reader),
      loop.READ_ONLY,
      until(1 - budget.plan_share),
      mcp=reader,
      max_steps=loop.STEPS["planner"],
  ), "")
  bp = blueprint.parse(reply)
  record("blueprint", bp.to_json())
  await session.log(f"blueprint: {'parsed' if bp.parsed else 'not parsed, using raw plan'}")
  plan = blueprint.render(bp)

  tests = await soft(
      session, "tester", checks.write(session, kind, task, plan, until(1 - budget.plan_share - TESTER_SHARE), reader),
      None,
  )
  record("checks", {
      "readable": tests is not None,
      "written": [{"name": c.name, "kind": c.kind, "hard": c.hard} for c in tests or []],
  })
  tests = tests or []
  if await soft(session, "install checks", checks.install(session, tests), False) is False:
    tests = []
  brief = f"{task}\n\n## Blueprint\n{plan}{learned}"
  if tests:
    brief += (
        "\n\n## Checks\nThese checks run on your deliverables when you finish; each exits 0 when it holds. Run"
        f" them as you work. They are rewritten before every run, so fix the deliverables, not the checks.\n"
        f"{checks.listing(tests)}"
    )
  work = conversation(WORKER, session, brief, writer)
  summary = await soft(
      session, "worker", loop.agent(session, work, loop.TOOLS, until(budget.check_share), final=True, mcp=writer), None
  )
  rounds = 0
  for _ in range(budget.fix_rounds):
    if not time_for(until(budget.check_share / 2)):
      break
    no_verdict = ([], {"written": len(tests), "passed": 0, "failed": 0, "flaky": 0, "broken": len(tests)})
    failed, counts = await soft(session, "checks", checks.run(session, tests), no_verdict)
    if loop.calls_used(session) >= REVIEW_BUDGET_SHARE * loop.CALL_BUDGET:
      record("review", {"round": rounds + 1, "checks": counts, "skipped_lenses": "budget", "blocking": len(failed)})
      await session.log("review: call budget mostly used; lenses skipped")
      if not failed or not time_for(loop.WRAP_UP_SEC) or loop.calls_used(session) >= loop.CALL_BUDGET:
        break
      rounds += 1
      work.append({"role": "user", "content": f"These held checks fail:\n{review.fix_request(failed)}\n\nFix them,"
                   " run each check given, then reply with your updated brief."})
      summary = await soft(
          session, "fix", loop.agent(session, work, loop.TOOLS, loop.WRAP_UP_SEC, final=True, mcp=writer), None
      ) or summary
      continue
    if policy.skip_lenses and tests and counts["passed"] == counts["written"]:
      record("review", {"round": rounds + 1, "checks": counts, "skipped_lenses": True, "blocking": 0})
      await session.log("review: held checks all pass and calibration trusts them; lenses skipped")
      break
    findings, unread = await soft(session, "review", review.review(
        session, kind, task, plan + learned, summary or "", until(budget.check_share / 2), reader
    ), ([], ["all"]))
    findings = review.merge(failed + findings)
    gaps = review.blocking(findings)
    await session.log(f"review: {len(findings)} findings, {len(gaps)} proven or unrefuted")
    record("review", {
        "round": rounds + 1, "checks": counts, "lenses": review.stats(findings), "unread": unread, "blocking": len(gaps)
    })
    if not gaps or not time_for(loop.WRAP_UP_SEC):
      break
    rounds += 1
    work.append({
        "role": "user",
        "content": (
            f"Reviewers checked your files and proved these gaps:\n{review.fix_request(findings)}\n\nFix them,"
            " run each check given, then reply with your updated brief."
        ),
    })
    summary = await soft(
        session, "fix", loop.agent(session, work, loop.TOOLS, loop.WRAP_UP_SEC, final=True, mcp=writer), None
    ) or summary
  record("done", {"fix_rounds": rounds, "seconds_left": session.time_left(), "calls": loop.calls_used(session)})
  return summary or session.final_message

