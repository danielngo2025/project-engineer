"""The writeup's figures, drawn from the run ledger.

  python experiments/figures.py --main F-glm --compare A-glm,F-glm,F-oss --out docs/figures

architecture.png, score_vs_cost.png, failures.png (failure causes come from experiments/failures.json when it
exists: {"<task>": "<cause>"}, written after reading the run's trajectories) and cover.png.
"""

import argparse
import collections
import json
import pathlib
import statistics
import sys
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # pylint: disable=g-import-not-at-top
from matplotlib import patches  # pylint: disable=g-import-not-at-top

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from experiments import ledger  # pylint: disable=g-import-not-at-top

CAUSES = pathlib.Path(__file__).with_name("failures.json")
BANDS = (  # label, test, colour
    ("full (>= 0.8)", lambda r: r["measured"] and r["score"] >= 0.8, "#2e7d32"),
    ("partial (0.4-0.8)", lambda r: r["measured"] and 0.4 <= r["score"] < 0.8, "#9ccc65"),
    ("low (0-0.4)", lambda r: r["measured"] and 0 < r["score"] < 0.4, "#ffb74d"),
    ("zero", lambda r: r["measured"] and r["score"] == 0, "#e53935"),
    ("unmeasured", lambda r: not r["measured"], "#9e9e9e"),
)
STEPS = [
    ("Task", "instruction + files\n(+ MCP apps)"),
    ("Classify", "rules: discipline,\ntier, budget"),
    ("Blueprint", "frozen plan:\ndone-when, checks,\npredicted score"),
    ("Tester", "executable checks\nwritten before work,\nheld by harness"),
    ("Worker", "tools in the task\ncontainer, follows\nthe blueprint"),
    ("Verify", "held checks (rerun\nbefore blaming) +\nreview lenses"),
    ("Proof gate", "a finding counts\nonly with a failing\ncommand or a\nfailed refutation"),
]


def architecture(path):
  """16:9 (Kaggle crops to it): the seven steps snake over two rows, offline tools in a right-hand column."""
  fig = plt.figure(figsize=(12, 6.75))
  ax = fig.add_axes([0, 0, 1, 1])
  ax.set_xlim(0, 12)
  ax.set_ylim(0, 6.75)
  ax.axis("off")
  w, h, step = 1.85, 1.5, 2.15
  arrow = {"arrowstyle": "->", "lw": 1.5}

  def box(x, y, name, text):
    ax.add_patch(patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04", fc="#e3f2fd", ec="#1565c0"))
    ax.text(x + w / 2, y + h - 0.28, name, ha="center", va="center", fontsize=11.5, weight="bold")
    ax.text(x + w / 2, y + 0.58, text, ha="center", va="center", fontsize=8)

  top, low = 4.5, 2.2
  for i, (name, text) in enumerate(STEPS[:4]):
    box(0.25 + i * step, top, name, text)
    if i:
      ax.annotate("", (0.25 + i * step - 0.03, top + h / 2), (0.25 + i * step - 0.29, top + h / 2), arrowprops=arrow)
  for j, (name, text) in enumerate(STEPS[4:]):
    x = 0.25 + (3 - j) * step
    box(x, low, name, text)
    if j:
      ax.annotate("", (x + w + 0.03, low + h / 2), (x + w + 0.29, low + h / 2), arrowprops=arrow)
  right = 0.25 + 3 * step + w / 2
  ax.annotate("", (right, low + h + 0.06), (right, top - 0.06), arrowprops=arrow)
  # fix loop: proof gate back to worker
  ax.annotate("", (right, low - 0.06), (0.25 + step + w / 2, low - 0.06),
              arrowprops={**arrow, "color": "#c62828", "connectionstyle": "arc3,rad=0.2"})
  ax.text(0.25 + 2 * step + w / 2, 1.45, "proven gaps -> fix round (budget by tier)", ha="center", fontsize=10,
          color="#c62828")
  ax.text(0.15, 6.4, "Per task, in the 6-hour container", fontsize=12, color="#1565c0", weight="bold")
  ax.plot([8.75, 8.75], [0.4, 6.5], color="#bdbdbd", lw=1, ls="--")
  ax.text(9.0, 6.4, "Offline, between dev runs", fontsize=12, color="#ef6c00", weight="bold")
  offline = [("Run ledger", "every task: tier, prediction,\nchecks, lens findings,\nscore, cost"),
             ("Calibration", "Wilson bounds per\ndiscipline/tier: raise tier,\nearn skipping lenses"),
             ("Lessons", "general rules from train-split\nfailures, kept only if\nheld-out score rises")]
  for i, (name, text) in enumerate(offline):
    y = 4.45 - i * 1.9
    ax.add_patch(patches.FancyBboxPatch((9.0, y), 2.75, 1.55, boxstyle="round,pad=0.04", fc="#fff3e0", ec="#ef6c00"))
    ax.text(10.375, y + 1.25, name, ha="center", fontsize=11, weight="bold")
    ax.text(10.375, y + 0.6, text, ha="center", va="center", fontsize=8.5)
  fig.savefig(path, dpi=160)
  plt.close(fig)


def per_label(rows):
  out = collections.defaultdict(list)
  for r in rows:
    out[r["label"]].append(r)
  return out


def score_vs_cost(rows, labels, path, tasks=None, names=None):
  """tasks: when given, only these tasks count, so every label is compared on the same set."""
  fig = plt.figure(figsize=(12, 6.75))  # 16:9, Kaggle's gallery crop
  ax = fig.add_axes([0.07, 0.1, 0.6, 0.8])
  groups = per_label([r for r in rows if tasks is None or r["task"] in tasks])
  use_cost = all(r.get("cost") is not None for label in labels for r in groups[label] if r["measured"])
  for label in labels:
    rs = groups.get(label) or []
    if not rs:
      continue
    x = [r["cost"] if use_cost else (r["output_tokens"] or 0) / 1e3 for r in rs if r["measured"]]
    y = [r["score"] for r in rs if r["measured"]]
    sc = ax.scatter(x, y, s=12, alpha=0.3)
    mean_x = statistics.fmean(x) if x else 0
    mean_y = statistics.fmean(r["score"] for r in rs)  # unmeasured count 0, as on the leaderboard
    name = (names or {}).get(label, label)
    ax.scatter([mean_x], [mean_y], s=120, color=sc.get_facecolor()[0][:3], edgecolor="black", zorder=3,
               label=f"{name}: {mean_y:.3f} at ${mean_x:.2f}" if use_cost else f"{name}: {mean_y:.3f}")
  ax.set_xlabel("model cost per task (USD)" if use_cost else "output tokens per task (thousands)")
  ax.set_ylabel("dev score (0-1)")
  ax.set_title(f"Dev score vs compute{f' on {len(tasks)} shared tasks' if tasks else ''}: tasks (dots), means (circles)")
  ax.grid(alpha=0.3)
  ax.legend(fontsize=10, loc="upper left", bbox_to_anchor=(1.02, 1), title="run means", title_fontsize=11)
  fig.savefig(path, dpi=160)
  plt.close(fig)


def failures(rows, label, path):
  rs = [r for r in rows if r["label"] == label]
  runs = sorted({r["run"] for r in rs})
  rs = [r for r in rs if r["run"] == runs[-1]] if runs else []  # one run: one bar per task
  causes = json.loads(CAUSES.read_text()) if CAUSES.is_file() else {}
  fig, axes = plt.subplots(1, 2 if causes else 1, figsize=(12, 6.75), squeeze=False)  # 16:9
  ax = axes[0][0]
  disciplines = sorted({r["discipline"] for r in rs})
  left = [0] * len(disciplines)
  for name, test, colour in BANDS:
    counts = [sum(1 for r in rs if r["discipline"] == d and test(r)) for d in disciplines]
    ax.barh(disciplines, counts, left=left, color=colour, label=name)
    left = [a + b for a, b in zip(left, counts)]
  ax.set_xlabel("dev tasks")
  ax.set_title(f"{len(rs)} dev tasks by outcome and discipline")
  ax.legend(fontsize=8, loc="upper left", bbox_to_anchor=(0, -0.15), ncol=5, frameon=False)
  if causes:
    weak = [r["task"] for r in rs if not r["measured"] or r["score"] < 0.8]
    count = collections.Counter(causes.get(t, "not yet analysed") for t in weak)
    names = [n for n, _ in count.most_common()][::-1]
    axes[0][1].barh(names, [count[n] for n in names], color="#e53935")
    axes[0][1].set_xlabel("tasks scoring under 0.8")
    axes[0][1].set_title("Main cause of lost score")
  fig.tight_layout(rect=(0, 0.06, 1, 1))
  fig.savefig(path, dpi=160)
  plt.close(fig)


def cover(path, headline, subtitle=""):
  """The writeup's card: its title (name + headline) and subtitle."""
  fig = plt.figure(figsize=(12, 6.3))
  fig.patch.set_facecolor("#0d47a1")
  fig.text(0.06, 0.70, "Project Engineer", fontsize=46, color="white", weight="bold")
  fig.text(0.06, 0.56, headline, fontsize=26, color="white")
  fig.text(0.06, 0.40, "\n".join(textwrap.wrap(subtitle, 70)), fontsize=17, color="#bbdefb", va="top",
           linespacing=1.5)
  fig.text(0.06, 0.10, "PLE: Physical-Engineering's Last Exam", fontsize=13, color="#90caf9")
  fig.savefig(path, dpi=100)
  plt.close(fig)


def main():
  ap = argparse.ArgumentParser()
  ap.add_argument("--main", required=True, help="ledger label of the entry's run, for the failure figure")
  ap.add_argument("--compare", required=True, help="comma-separated labels for the score-vs-cost figure")
  ap.add_argument("--shared", help="plot score vs cost only on the tasks this label ran")
  ap.add_argument("--names", default="", help="label=display name pairs, comma-separated")
  ap.add_argument("--headline", default="Blueprint, held checks, proof-gated review, calibration, lessons")
  ap.add_argument("--subtitle", default="", help="the writeup's subtitle, for the cover")
  ap.add_argument("--out", default="docs/figures")
  a = ap.parse_args()
  out = pathlib.Path(a.out)
  out.mkdir(parents=True, exist_ok=True)
  rows = ledger.load()
  architecture(out / "architecture.png")
  shared = {r["task"] for r in rows if r["label"] == a.shared} if a.shared else None
  names = dict(pair.split("=", 1) for pair in a.names.split(",") if "=" in pair)
  score_vs_cost(rows, a.compare.split(","), out / "score_vs_cost.png", shared, names)
  failures(rows, a.main, out / "failures.png")
  cover(out / "cover.png", a.headline, a.subtitle)
  print(f"wrote {', '.join(sorted(p.name for p in out.glob('*.png')))} to {out}")


if __name__ == "__main__":
  main()
