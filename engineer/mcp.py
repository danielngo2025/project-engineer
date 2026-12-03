"""The task's own MCP tools (documents, spreadsheets, email, CAD), ported from the custom-openai sample.

Small catalogs become direct function tools; large ones are reached through mcp_find and mcp_call.
Read-only roles (planner, verifier) get every tool except those that declare or are named for a change;
like their bash, the rest is held by the prompt's "do not change anything".
"""

import json
import re

import taskbridge

RESULT_CHARS = 30_000
DIRECT_CHARS = 40_000  # schema JSON above this goes behind mcp_find
MAX_TOOLS = 128
# A tool without hints counts as changing something when its name starts with one of these.
WRITE_VERBS = re.compile(
    r"^(send|create|write|update|delete|remove|edit|set|put|post|add|insert|move|rename|upload|save|modify"
    r"|replace|append|submit|reply|forward|draft|apply|patch|commit|clear|reset|run|execute)(_|$)"
)

FIND = {
    "type": "function",
    "function": {
        "name": "mcp_find",
        "description": "Show the description and parameters of the task's own tools that match a query.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "A tool name, or words describing what you need."}},
            "required": ["query"],
        },
    },
}
CALL = {
    "type": "function",
    "function": {
        "name": "mcp_call",
        "description": "Run one of the task's own tools.",
        "parameters": {
            "type": "object",
            "properties": {"tool": {"type": "string", "description": "The tool's name as listed."}, "arguments": {"type": "object"}},
            "required": ["tool", "arguments"],
        },
    },
}


def unique_name(name, taken):
  candidate, n = name[:64], 1
  while candidate in taken:
    n += 1
    candidate = f"{name[:63 - len(str(n))]}_{n}"
  return candidate


def reads_only(spec):
  hints = spec.get("annotations") or {}
  if hints.get("readOnlyHint") is True:
    return True
  if hints.get("readOnlyHint") is False or hints.get("destructiveHint") is True:
    return False
  snake = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", spec.get("name", "")).lower()
  return not WRITE_VERBS.match(snake)


class Server(taskbridge.MCPClient):

  def __init__(self, session, spec):
    super().__init__(session, spec["url"], client="project-engineer")
    self.name = spec["name"]
    self.tools = []

  async def start(self):
    await self.initialize()
    self.tools = await self.list_tools()

  async def call(self, name, arguments):
    result = await self.call_tool(name, arguments)
    parts = []
    for item in result.get("content") if isinstance(result.get("content"), list) else []:
      kind = item.get("type") if isinstance(item, dict) else None
      if kind == "text":
        parts.append(str(item.get("text", "")))
      elif kind == "resource":
        parts.append(json.dumps(item.get("resource"))[:RESULT_CHARS])
      elif kind == "resource_link":
        parts.append(json.dumps(item)[:RESULT_CHARS])
      else:
        parts.append(f"[{kind or 'unknown'} content not shown]")
    if not parts and result.get("structuredContent") is not None:
      parts.append(json.dumps(result["structuredContent"]))
    text = "\n".join(parts) or "(no content)"
    return f"error: {text}" if result.get("isError") else text


def function(name, spec):
  params = {k: v for k, v in (spec.get("inputSchema") or {}).items() if k != "$schema"}
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": (spec.get("description") or spec["name"])[:1024],
          "parameters": params or {"type": "object", "properties": {}},
      },
  }


class View:
  """The MCP tools one role may use: its function tools, prompt section and dispatcher."""

  def __init__(self, entries, base_tools):
    self.entries = entries  # function name -> (server, tool spec)
    functions = [function(n, s) for n, (_, s) in entries.items()]
    if not entries:
      self.tools, self.prompt = [], ""
    elif len(json.dumps(functions)) <= DIRECT_CHARS and base_tools + len(functions) <= MAX_TOOLS:
      self.tools = functions
      self.prompt = "\n\nThe task also offers its own tools (the functions named <server>__<tool>)."
    else:
      self.tools = [FIND, CALL]
      servers = {}
      for n, (server, _) in entries.items():
        servers.setdefault(server.name, []).append(n)
      listing = "\n".join(f"{s}: {', '.join(names)}" for s, names in servers.items())
      self.prompt = (
          "\n\nThe task also offers its own tools, listed below by server. Call mcp_find to see a tool's"
          f" parameters, then mcp_call to run it.\n{listing}"
      )
    self.names = {t["function"]["name"] for t in self.tools}

  def find(self, query):
    words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if w]

    def score(item):
      name, (_, spec) = item
      text = f"{name} {spec.get('description') or ''}".lower()
      return (query == name) * 100 + sum(w in name.lower() for w in words) * 3 + sum(w in text for w in words)

    best = [i for i in sorted(self.entries.items(), key=score, reverse=True)[:8] if score(i) > 0]
    if not best:
      return f"no tool matches {query!r}; the names are listed in the system prompt"
    found = [
        f"{n}: {(s.get('description') or '')[:400]}\nparameters: {json.dumps(s.get('inputSchema') or {})}"
        for n, (_, s) in best
    ]
    while len(found) > 1 and len("\n\n".join(found)) > RESULT_CHARS:
      found.pop()
    return "\n\n".join(found)

  async def run(self, name, args):
    try:
      if name == "mcp_find":
        return self.find(str(args.get("query", "")))
      if name == "mcp_call":
        name, args = str(args.get("tool", "")), args.get("arguments") or {}
        args = json.loads(args) if isinstance(args, str) else args
      if name not in self.entries:
        return f"error: no tool named {name!r} for this step; use mcp_find"
      server, spec = self.entries[name]
      return await server.call(spec["name"], args)
    except (taskbridge.TaskError, RuntimeError, ValueError, TypeError, AttributeError) as exc:
      return f"error: {type(exc).__name__}: {exc}"


class Catalog:
  """Every MCP tool the task serves, connected once per task."""

  def __init__(self):
    self.entries = {}

  @classmethod
  async def connect(cls, session):
    catalog = cls()
    for spec in session.mcp_servers:
      server = Server(session, spec)
      try:
        await server.start()
      except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
        await session.log(f"MCP server {server.name} unavailable: {exc}")
        continue
      for t in server.tools:
        name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{server.name}__{t['name']}")
        catalog.entries[unique_name(name, catalog.entries)] = (server, t)
      await session.log(f"MCP server {server.name}: {len(server.tools)} tools")
    return catalog

  def view(self, read_only, base_tools):
    entries = {n: e for n, e in self.entries.items() if not read_only or reads_only(e[1])}
    return View(entries, base_tools)
