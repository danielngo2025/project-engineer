import json

from experiments import figures
from experiments import ledger


def rows():
  out = []
  for label, base in (("A", 0.3), ("F", 0.5)):
    for n, d in enumerate(["civil", "civil", "mechanical", "electrical"]):
      out.append({"label": label, "run": "r1", "task": f"t{n}", "discipline": d, "measured": n != 3,
                  "score": [base, 0.9, 0.0, 0.0][n], "cost": 0.5 + n, "output_tokens": 1000 * n})
  return out


def test_figures_render(tmp_path, monkeypatch):
  monkeypatch.setattr(figures, "CAUSES", tmp_path / "failures.json")
  (tmp_path / "failures.json").write_text(json.dumps({"t0": "unit error", "t2": "stopped early"}))
  figures.architecture(tmp_path / "a.png")
  figures.score_vs_cost(rows(), ["A", "F"], tmp_path / "s.png")
  figures.failures(rows(), "F", tmp_path / "f.png")
  figures.cover(tmp_path / "c.png", "headline")
  assert all((tmp_path / f"{n}.png").stat().st_size > 1000 for n in "asfc")


def test_cost_uses_cached_price():
  tokens = {"input": 1_000_000, "cache": 500_000, "output": 100_000}
  assert ledger.cost("google-cloud/glm-5.2", tokens) == round((0.5 * 1.40 + 0.5 * 0.14 + 0.1 * 4.40), 4)
  assert ledger.cost("google-cloud/unknown", tokens) is None
  assert ledger.cost("google-cloud/glm-5.2", None) is None


def test_score_vs_cost_on_shared_tasks(tmp_path):
  figures.score_vs_cost(rows(), ["A", "F"], tmp_path / "s.png", tasks={"t0", "t1"})
  assert (tmp_path / "s.png").stat().st_size > 1000
