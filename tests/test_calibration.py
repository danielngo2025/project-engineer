import json

from engineer import calibration
from engineer import classify
from experiments import calibrate

MODEL = "claude-opus-5-5"


def row(score, predicted=None, clean=True, blocking=0, tier="low"):
  return {"measured": True, "classified": "civil", "base_tier": tier, "model": MODEL, "score": score,
          "predicted": predicted, "checks_clean": clean, "lenses_ran": True, "first_blocking": blocking}


def test_wilson_bounds_shrink_with_more_evidence():
  assert calibrate.wilson(0, 0) == (0.0, 1.0)
  assert calibrate.wilson(0, 5)[1] > 0.4  # five clean tasks are not proof
  assert calibrate.wilson(0, 20)[1] < 0.2


def test_skip_lenses_needs_enough_clean_tasks_with_no_lens_catch():
  few = calibrate.table([row(0.9)] * 5)["groups"][f"civil/low/{MODEL}"]
  assert not few["skip_lenses"]
  many = calibrate.table([row(0.9)] * 20)["groups"][f"civil/low/{MODEL}"]
  assert many["skip_lenses"] and many["bad_when_clean"] == 0
  caught = calibrate.table([row(0.9)] * 19 + [row(0.9, blocking=1)] * 5)["groups"][f"civil/low/{MODEL}"]
  assert not caught["skip_lenses"] and caught["bad_when_clean"] == 5


def test_raise_tier_when_predictions_run_high():
  g = calibrate.table([row(0.3, predicted=0.8)] * 3)["groups"][f"civil/low/{MODEL}"]
  assert g["raise_tier"] and g["prediction_bias"] == 0.5
  assert not calibrate.table([row(0.3, predicted=0.8)] * 2)["groups"][f"civil/low/{MODEL}"]["raise_tier"]


def test_adjust_raises_tier_and_keeps_the_group_key():
  kind = classify.classify("Write the settlement memo to /app/files/memo.docx")
  assert kind.tier == kind.base_tier == "low"
  raised, policy = calibration.adjust(kind, MODEL, {f"civil/low/{MODEL}": {"raise_tier": True, "skip_lenses": True}})
  assert (raised.tier, raised.base_tier, raised.budget) == ("medium", "low", classify.BUDGETS["medium"])
  assert policy.raised and policy.skip_lenses
  same, policy = calibration.adjust(kind, "other-model", {f"civil/low/{MODEL}": {"raise_tier": True}})
  assert same == kind and not policy.raised and not policy.skip_lenses


def test_load_tolerates_missing_or_bad_files(tmp_path):
  assert calibration.load(tmp_path / "none.json") == {}
  (tmp_path / "bad.json").write_text("{")
  assert calibration.load(tmp_path / "bad.json") == {}
  (tmp_path / "ok.json").write_text(json.dumps({"groups": {"a": {}}}))
  assert calibration.load(tmp_path / "ok.json") == {"a": {}}
