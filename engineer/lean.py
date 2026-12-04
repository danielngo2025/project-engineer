"""Lean pipeline: the sample's plan, work, verify, with the worker proving the task's hard rules itself.

Dev runs showed the full pipeline's blueprint, tester and lenses spend calls the worker needed without raising the
score, so this keeps one planner, one verifier and our loop's reliability (soft stages, call budget, context cuts).
"""

import json
import sys

from engineer import classify
from engineer import loop
from engineer import mcp

PLAN_SHARE = 0.1
CHECK_SHARE = 0.25
MAX_FIX_ROUNDS = 2
VERIFY_STEPS = 15
# Past this share of the call budget the worker's answer stands: a verify round needs calls to act on
VERIFY_BUDGET_SHARE = 0.85

HARD_RULES = """Hard rules come first: every must, shall, limit, clearance, required file and format the task \
states. One broken hard rule can cap the whole score, so read each at its strictest (full element sizes, never \
centrelines) and prove it with a command against the deliverable, not from memory."""

PLANNER = f"""You plan an engineering task that another engineer will carry out in a Linux container with no \
internet access. Inspect the task's files with your tools (bash starts in {{workdir}}), but do not create or change \
any file. Then reply with the plan. Start with a numbered list of the task's hard rules, each with the command that \
would prove it holds. Then each deliverable with its exact path and format, what it must contain, and the data and \
method to use. {HARD_RULES}"""

WORKER = f"""You are an expert engineer working on a task in a Linux container with no internet access. Your tools \
act inside it, and bash starts in {{workdir}}. A plan for the task follows it; use it, and correct it where the files \
show it is wrong. Compute with code, not by hand. Write each deliverable exactly where and in the format the task \
asks. {HARD_RULES} Before you finish, run the proof of every hard rule and fix any that fail. When you are done, \
reply without calling a tool: each deliverable, where it is, the key results, and each hard rule with the command \
that proved it."""

VERIFIER = f"""You check an engineer's work on a task in a Linux container. You get the task, the plan, and the \
engineer's summary. Open every deliverable with your tools (bash starts in {{workdir}}) and check it against the \
task: the path, the format, every part the task asks for, and the key numbers, recomputed. {HARD_RULES} Do not \
create or change any file. If everything holds, reply with the single word PASS and nothing else. Otherwise reply \
with a numbered list of the gaps, hard rules first, each with the command that shows it."""


def record(kind, data):
  print(f"PE {kind} {json.dumps(data, default=str)}", file=sys.stderr, flush=True)


async def solve(session, soft, files):
  """Runs one task; soft wraps a stage so a failure is recorded and the task goes on."""
  total = session.time_left()

  def until(share):
    return 0 if total is None else total * share

  def time_for(wrap_up):
    left = session.time_left()
    return left is None or left - wrap_up >= loop.MIN_STEP_SEC

  task = session.instruction
  kind = classify.classify(task, files, bool(session.mcp_servers))
  catalog = await soft(session, "mcp", mcp.Catalog.connect(session), mcp.Catalog())
  reader = catalog.view(read_only=True, base_tools=len(loop.READ_ONLY))
  writer = catalog.view(read_only=False, base_tools=len(loop.TOOLS))
  record("classify", {**kind.to_json(), "pipeline": "lean", "mcp_tools": len(catalog.entries)})

  def conversation(system, prompt, view):
    messages = loop.conversation(system, session, prompt)
    messages[0]["content"] += view.prompt  # appended after formatting: tool names may hold braces
    return messages

  plan = await soft(session, "planner", loop.agent(
      session, conversation(PLANNER, task, reader), loop.READ_ONLY, until(1 - PLAN_SHARE), mcp=reader,
      max_steps=loop.STEPS["planner"],
  ), "")
  work = conversation(WORKER, f"{task}\n\n## Plan\n{plan or '(no plan: work from the task)'}", writer)
  summary = await soft(
      session, "worker", loop.agent(session, work, loop.TOOLS, until(CHECK_SHARE), final=True, mcp=writer), None
  )
  rounds = 0
  for _ in range(MAX_FIX_ROUNDS):
    if not time_for(until(CHECK_SHARE / 2)) or loop.calls_used(session) >= VERIFY_BUDGET_SHARE * loop.CALL_BUDGET:
      break
    verdict = await soft(session, "review", loop.agent(
        session,
        conversation(VERIFIER, f"{task}\n\n## Plan\n{plan}\n\n## Engineer's summary\n{summary or ''}", reader),
        loop.READ_ONLY, until(CHECK_SHARE / 2), mcp=reader, max_steps=VERIFY_STEPS,
    ), "")
    passed = verdict.strip().upper().startswith("PASS")
    record("review", {"round": rounds + 1, "verdict": "pass" if passed else "gaps" if verdict else "none"})
    if passed or not verdict.strip() or not time_for(loop.WRAP_UP_SEC):
      break
    rounds += 1
    work.append({"role": "user", "content": f"A reviewer found these gaps:\n{verdict}\n\nFix them, prove each hard"
                 " rule again, then reply with your updated summary."})
    summary = await soft(
        session, "fix", loop.agent(session, work, loop.TOOLS, loop.WRAP_UP_SEC, final=True, mcp=writer), None
    ) or summary
  record("done", {"fix_rounds": rounds, "seconds_left": session.time_left(), "calls": loop.calls_used(session)})
  return summary or session.final_message
