import asyncio
import json
import subprocess
import sys

from engineer import checks


def test_parse_cleans_names_kinds_and_limit():
  reply = json.dumps({"checks": [
      {"name": "Load Sum!", "kind": "differential", "hard": 1, "script": "assert True"},
      {"name": "load sum", "kind": "vibes", "script": "assert True"},
      {"name": "empty", "script": "  "},
      {"name": "x", "script": "assert True"},
  ]})
  parsed = checks.parse(reply, limit=2)
  assert [(c.name, c.kind, c.hard) for c in parsed] == [("load_sum", "differential", True), ("load_sum_2", "property", False)]
  assert checks.parse("not json", 4) is None
  assert checks.parse('{"checks": []}', 4) == []


def run_runner(tmp_path, script):
  (tmp_path / "_run.py").write_text(checks.RUNNER)
  (tmp_path / "c.py").write_text(script)
  return subprocess.run([sys.executable, str(tmp_path / "_run.py"), str(tmp_path / "c.py")], capture_output=True, text=True)


def test_runner_maps_assert_to_1_and_errors_to_2(tmp_path):
  assert run_runner(tmp_path, "assert 1 + 1 == 2").returncode == 0
  failed = run_runner(tmp_path, "assert 31 <= 25, 'settlement 31 mm > 25 mm'")
  assert (failed.returncode, failed.stdout.strip()) == (1, "FAILED: settlement 31 mm > 25 mm")
  broken = run_runner(tmp_path, "import not_a_package")
  assert broken.returncode == 2 and broken.stdout.startswith("BROKEN: ModuleNotFoundError")
  assert run_runner(tmp_path, "import sys; sys.exit(1)").returncode == 1


class Session:
  def __init__(self, codes):
    self.codes, self.files = codes, {}

  async def write_file(self, path, content):
    self.files[path] = content

  async def exec(self, command, timeout_sec=120):
    code = self.codes[command].pop(0)
    return {"exit_code": code, "timed_out": code is None, "output": "FAILED: too hot\n"}


def test_run_rewrites_scripts_and_counts_outcomes():
  cs = [checks.Check(n, "property", n == "hot", "assert x") for n in ("ok", "hot", "flaky", "broken", "slow")]
  session = Session({c.command: codes for c, codes in zip(cs, ([0], [1, 1], [1, 0], [2], [None]))})
  session.files["/tmp/pe-checks/hot.py"] = "assert True  # the worker's edit"
  findings, counts = asyncio.run(checks.run(session, cs))
  assert counts == {"written": 5, "passed": 1, "failed": 1, "flaky": 1, "broken": 2}
  assert session.files["/tmp/pe-checks/hot.py"] == "assert x"
  [f] = findings
  assert (f.severity, f.status, f.claim, f.lens) == ("critical", "proven", "FAILED: too hot", "check:property")
