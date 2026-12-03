import asyncio
import json

from engineer import loop
from engineer import mcp


class FakeServer:
  name = "office"

  def __init__(self):
    self.calls = []

  async def call(self, name, args):
    self.calls.append((name, args))
    return f"ok {name}"


def catalog(specs):
  c, server = mcp.Catalog(), FakeServer()
  c.entries = {f"office__{s['name']}": (server, s) for s in specs}
  return c, server


SPECS = [
    {"name": "getSheet", "description": "Read a sheet", "inputSchema": {"type": "object", "$schema": "x"}},
    {"name": "write_cell", "description": "Write a cell"},
    {"name": "send_email", "annotations": {"readOnlyHint": False}},
    {"name": "render", "annotations": {"readOnlyHint": True}},
]


def test_read_only_unless_hinted_or_named_for_a_change():
  assert [mcp.reads_only(s) for s in SPECS] == [True, False, False, True]
  assert mcp.reads_only({"name": "secret_word"})  # the kit's MCP test tool: no hint, no write verb
  assert mcp.reads_only({"name": "settings"})  # "set" only counts as a whole word
  assert not mcp.reads_only({"name": "sendEmail"})
  assert not mcp.reads_only({"name": "export_pdf", "annotations": {"destructiveHint": True}})


def test_unique_names_stay_within_64_chars():
  assert mcp.unique_name("a", {"a": 1}) == "a_2"
  assert len(mcp.unique_name("x" * 70, {"x" * 64: 1})) == 64


def test_small_catalog_is_direct_and_strips_schema_key():
  c, _ = catalog(SPECS)
  view = c.view(read_only=True, base_tools=2)
  assert view.names == {"office__getSheet", "office__render"}
  sheet = next(t for t in view.tools if t["function"]["name"] == "office__getSheet")
  assert "$schema" not in sheet["function"]["parameters"]
  assert "<server>__<tool>" in view.prompt


def test_large_catalog_goes_behind_find_and_call():
  specs = [{"name": f"get_{i}", "description": "d" * 500} for i in range(130)]
  c, _ = catalog(specs)
  view = c.view(read_only=False, base_tools=3)
  assert view.names == {"mcp_find", "mcp_call"}
  assert "office: office__get_0" in view.prompt
  assert "office__get_7" in view.find("get_7")


def test_read_only_view_refuses_write_tools_through_mcp_call():
  c, server = catalog(SPECS)
  view = mcp.View({n: e for n, e in c.entries.items() if mcp.reads_only(e[1])}, base_tools=2)
  view.tools, view.names = [mcp.FIND, mcp.CALL], {"mcp_find", "mcp_call"}  # force catalog mode
  refused = asyncio.run(view.run("mcp_call", {"tool": "office__write_cell", "arguments": {}}))
  assert refused.startswith("error: no tool named 'office__write_cell'")
  assert asyncio.run(view.run("mcp_call", {"tool": "office__render", "arguments": '{"page": 1}'})) == "ok render"
  assert server.calls == [("render", {"page": 1})]


def test_loop_dispatches_mcp_calls_to_the_view():
  c, server = catalog(SPECS)
  view = c.view(read_only=False, base_tools=3)
  fn = {"name": "office__write_cell", "arguments": json.dumps({"cell": "A1"})}
  assert asyncio.run(loop.run_tool(None, fn, view)) == "ok write_cell"
  assert server.calls == [("write_cell", {"cell": "A1"})]


def test_server_formats_tool_results():
  class Stub(mcp.Server):
    def __init__(self, result):
      self.result = result

    async def call_tool(self, name, arguments):
      return self.result

  text = asyncio.run(Stub({"content": [{"type": "text", "text": "hi"}, {"type": "image"}]}).call("t", {}))
  assert text == "hi\n[image content not shown]"
  assert asyncio.run(Stub({"content": [], "structuredContent": {"a": 1}, "isError": True}).call("t", {})) == 'error: {"a": 1}'
