from engineer import classify


def test_discipline_from_vocabulary():
  assert classify.discipline_of("Size the 13.8 kV feeder cables and check voltage drop") == "electrical"
  assert classify.discipline_of("Check long-term settlement of spread footings on clay") == "civil"
  assert classify.discipline_of("Compute roof diaphragm shears for wind load") == "structural"
  assert classify.discipline_of("Route chilled-water piping around sprinkler heads") == "mechanical"
  assert classify.discipline_of("Write a short note") == "unknown"


def test_formats_from_paths_and_words():
  text = "Write the memo to /app/files/out/memo.docx and the cost workbook to /app/files/out/cost.xlsx"
  assert classify.formats_of(text) == ("spreadsheet", "word")
  assert classify.formats_of("Generate an IFC4 model at /app/out/site.ifc") == ("ifc",)


def test_single_memo_is_low_tier():
  c = classify.classify("Write a validation memo to /app/files/memo.docx", files=["a.pdf"] * 5)
  assert c.tier == "low"
  assert c.budget == classify.BUDGETS["low"]


def test_strict_deliverable_with_many_files_is_high_tier():
  c = classify.classify("Produce a clash-free model at /app/out/model.ifc", files=["f"] * 50)
  assert c.tier == "high"
  assert any("strict" in r for r in c.reasons)
  assert any("50 project files" in r for r in c.reasons)


def test_mcp_alone_is_medium_tier():
  assert classify.classify("Answer the email about the schedule", has_mcp=True).tier == "medium"


def test_medium_budget_matches_plan_verify():
  b = classify.BUDGETS["medium"]
  assert (b.plan_share, b.check_share, b.fix_rounds) == (0.1, 0.25, 2)
