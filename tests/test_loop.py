import asyncio
import types

from engineer import loop


class Session:
  workdir = "/app"
  final_message = ""

  def __init__(self):
    self.logs = []

  def time_left(self):
    return None

  async def log(self, text):
    self.logs.append(text)

  async def usage(self, *args):
    pass


def reply(prompt_tokens, tool=True, text=""):
  calls = [{"id": "c1", "type": "function", "function": {"name": "bash", "arguments": '{"command": "ls"}'}}]
  message = types.SimpleNamespace(
      content=text, tool_calls=calls if tool else None,
      model_dump=lambda **kw: {"role": "assistant", "content": text, **({"tool_calls": calls} if tool else {})},
  )
  usage = types.SimpleNamespace(prompt_tokens=prompt_tokens, completion_tokens=10, prompt_tokens_details=None)
  return types.SimpleNamespace(choices=[types.SimpleNamespace(message=message, finish_reason="stop")], usage=usage)


def fake(monkeypatch, replies, seen):
  async def create(**kw):
    seen.append({"tool_choice": kw["tool_choice"], "messages": [dict(m) for m in kw["messages"]]})
    return replies.pop(0)

  async def run_tool(session, fn, mcp=None):
    return "x" * 5000

  monkeypatch.setattr(loop.client.chat.completions, "create", create)
  monkeypatch.setattr(loop, "run_tool", run_tool)


def test_step_cap_asks_the_role_to_answer(monkeypatch):
  seen = []
  fake(monkeypatch, [reply(100), reply(100), reply(100, tool=False, text="answer")], seen)
  messages = loop.conversation("sys {workdir}", Session(), "go")
  assert asyncio.run(loop.agent(Session(), messages, loop.READ_ONLY, 0, max_steps=2)) == "answer"
  assert [s["tool_choice"] for s in seen] == ["auto", "auto", "none"]
  assert loop.WRAP_UP["content"] in str(seen[-1]["messages"][-1]["content"])


def test_prompt_over_budget_cuts_old_tool_results(monkeypatch):
  seen = []
  big = loop.CONTEXT_BUDGET + 1
  fake(monkeypatch, [reply(100), reply(100), reply(big), reply(100, tool=False, text="done")], seen)
  session = Session()
  messages = loop.conversation("sys {workdir}", session, "go")
  asyncio.run(loop.agent(session, messages, loop.READ_ONLY, 0))
  tools = [m for m in messages if m["role"] == "tool"]
  assert any("cut to save context" in m["content"] for m in tools)
  assert any("context full" in line for line in session.logs)


def test_leaked_harmony_call_is_run(monkeypatch):
  seen = []
  leaked = reply(100, tool=False, text='<|start|>assistant<|channel|>analysis to=functions.bash code<|message|>'
                 '{"command":"ls"}<|call|>')
  fake(monkeypatch, [leaked, reply(100, tool=False, text="final <|end|>")], seen)
  messages = loop.conversation("sys {workdir}", Session(), "go")
  assert asyncio.run(loop.agent(Session(), messages, loop.READ_ONLY, 0)) == "final"
  assert messages[2]["tool_calls"][0]["function"] == {"name": "bash", "arguments": '{"command":"ls"}'}
  assert messages[3]["role"] == "tool"


def test_leaked_calls_parse():
  assert loop.leaked_calls("plain answer") == []
  assert loop.leaked_calls("to=functions.read_file json<|message|>{\"path\": \"a\"}")[0]["function"]["name"] == "read_file"


def test_call_budget_wraps_up_every_role(monkeypatch):
  seen = []
  fake(monkeypatch, [reply(100), reply(100, tool=False, text="answer")], seen)
  session = Session()
  session.pe_calls = loop.CALL_BUDGET - 1
  messages = loop.conversation("sys {workdir}", session, "go")
  assert asyncio.run(loop.agent(session, messages, loop.TOOLS, 0)) == "answer"
  assert [s["tool_choice"] for s in seen] == ["auto", "none"]
