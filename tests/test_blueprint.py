import json

from engineer import blueprint

GOOD = {
    "outcome": ["memo.docx exists", "states the settlement in mm"],
    "how_it_works": ["read boring logs", "consolidation settlement per footing"],
    "produces": [{"path": "/app/files/memo.docx", "format": "docx", "contents": "verification memo"}, {"no": "path"}],
    "failure_modes": ["wrong clay layer thickness"],
    "checks": ["recompute settlement with a second method"],
    "predictions": {"score": 1.7, "hardest": "layer thickness"},
    "unknowns": ["groundwater depth"],
}


def test_parses_fenced_json():
  bp = blueprint.parse("Here it is:\n```json\n" + json.dumps(GOOD) + "\n```")
  assert bp.parsed
  assert bp.outcome == GOOD["outcome"]
  assert [p["path"] for p in bp.produces] == ["/app/files/memo.docx"]  # entries without a path are dropped
  assert bp.predictions == {"score": 1.0, "hardest": "layer thickness"}  # clamped to [0, 1]


def test_parses_bare_json_and_coerces_types():
  bp = blueprint.parse(json.dumps({"outcome": "one item", "checks": [{"run": "pytest"}], "predictions": "high"}))
  assert bp.outcome == ["one item"]
  assert bp.checks == ['{"run": "pytest"}']
  assert bp.predictions["score"] is None


def test_falls_back_to_raw_plan():
  bp = blueprint.parse("1. Read the drawings\n2. Write the memo")
  assert not bp.parsed
  assert blueprint.render(bp) == "1. Read the drawings\n2. Write the memo"
  assert not blueprint.parse("").parsed


def test_render_lists_sections_in_order():
  text = blueprint.render(blueprint.parse(json.dumps(GOOD)))
  assert text.index("### Done when") < text.index("### Deliverable files") < text.index("### Checks that prove it")
  assert "`/app/files/memo.docx` (docx)" in text
  assert "Unknowns" in text


def test_prompt_formats_with_workdir_only():
  assert "/app" in blueprint.PROMPT.format(workdir="/app")
