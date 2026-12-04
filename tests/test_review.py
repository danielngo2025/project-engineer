import asyncio
import json

from engineer import review


def finding(**kw):
  base = {"lens": "calculation", "severity": "medium", "where": "calc.xlsx B4", "claim": "load is 12 kN, not 15 kN"}
  return review.Finding(**{**base, **kw})


class Session:
  workdir = "/app"

  def __init__(self, codes):
    self.codes, self.ran = codes, []

  async def exec(self, command, timeout_sec=120):
    self.ran.append(command)
    code = self.codes[command]
    return {"exit_code": code, "timed_out": code is None}


def test_lenses_scale_with_tier_and_need_a_checklist():
  assert review.lenses_for("low", "civil") == ("completeness", "deliverable")
  assert review.lenses_for("high", "civil")[-1] == "discipline"
  assert "discipline" not in review.lenses_for("high", "unknown")
  assert "Soil and site parameters" in review.lens_prompt("discipline", "civil")
  assert '{"findings": [...]}' in review.lens_prompt("completeness", "civil").format(workdir="/app")


def test_parse_keeps_valid_findings_and_defaults_severity():
  reply = "```json\n" + json.dumps({"findings": [
      {"severity": "fatal", "where": "a", "claim": "x", "proof": {"command": "exit 1"}},
      {"severity": "low", "where": "b"},
      "junk",
  ]}) + "\n```"
  [f] = review.parse("deliverable", reply)
  assert (f.severity, f.command, f.lens) == ("medium", "exit 1", "deliverable")
  assert review.parse("deliverable", "no json here") is None
  assert review.parse("deliverable", '{"findings": []}') == []


def test_merge_joins_lenses_and_keeps_most_severe():
  a = finding(lens="completeness", severity="medium")
  b = finding(lens="calculation", severity="critical", command="exit 1")
  other = finding(where="memo.docx", claim="missing section 3")
  merged = review.merge([a, b, other])
  assert len(merged) == 2
  top = merged[0]
  assert (top.severity, top.command, top.lens) == ("critical", "exit 1", "calculation+completeness")


def test_prove_by_exit_code_and_refuse_writing_commands():
  fs = [finding(command="check1"), finding(command="check0"), finding(command="slow"), finding(command="rm -f out.docx"),
        finding(command="python3 -c 'print(1)' > /app/out.txt")]
  session = Session({"check1": 1, "check0": 0, "slow": None})
  asyncio.run(review.prove(session, fs))
  assert [f.status for f in fs] == ["proven", "dropped", "raised", "raised", "raised"]
  assert session.ran == ["check1", "check0", "slow"]  # writing commands never run


def test_refuter_decides_open_serious_claims(monkeypatch):
  seen = []

  async def agent(session, messages, tools, until, final=False, mcp=None, max_steps=None):
    seen.append(messages[-1]["content"])
    return '{"refuted": [2]}'

  monkeypatch.setattr(review.loop, "agent", agent)

  class View:
    prompt, names, tools = "", set(), []

  fs = [finding(claim="one"), finding(claim="two"), finding(claim="three", severity="low"), finding(status="proven")]
  asyncio.run(review.refute(Session({}), fs, 0, View()))
  assert [f.status for f in fs] == ["unrefuted", "dropped", "raised", "proven"]
  assert "1. [medium]" in seen[0] and "three" not in seen[0]


def test_fix_request_and_stats():
  fs = [finding(status="unrefuted", claim="minor wording", severity="low"),
        finding(status="unrefuted", claim="units missing"),
        finding(status="proven", severity="critical", claim="file missing", command="test -f a", lens="completeness+deliverable"),
        finding(status="dropped", claim="false alarm")]
  text = review.fix_request(fs)
  assert text.splitlines()[0].startswith("1. [critical]")
  assert "`test -f a` must exit 0" in text
  assert "minor wording" not in text and "false alarm" not in text
  s = review.stats(fs)
  assert s["completeness"] == {"raised": 1, "proven": 1, "unrefuted": 0, "dropped": 0}
  assert s["calculation"]["dropped"] == 1
