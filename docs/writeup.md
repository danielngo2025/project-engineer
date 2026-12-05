<!-- Kaggle Writeup. Under 2,000 words. Numbers come from experiments/ledger.jsonl. -->

# Project Engineer: on a mid-size open model, compute beats process

- Repo: https://github.com/danielngo2025/project-engineer
- Commit SHA: 4942ad117435e7493057d5d11d33851e057b520f
- Primary model_api: google-cloud/glm-5.2
- Other models tested: google-cloud/gpt-oss-120b
- Dev score (29 tasks): 0.160 | $3.26/task | 81 min/task (GLM 5.2 as judge; see §5)

## 1. Insights & Failures (25 pts)

Our entry runs GLM 5.2 through a six-stage engineering pipeline: blueprint, held checks, proof-gated review. **The
kit's own plan-verify sample beat every variant we built**, and seven controlled runs show why:

- **Compute, not structure, sets the score at this level.** Going from 60 to 150 calls per task took the entry from
  0.000 to 0.063 on the shared tasks. Removing the cap and restoring max reasoning took our pipeline to 0.115. The
  sample, uncapped at max reasoning, scored 0.176. Lean (the sample's flow under our caps) scored 0.095. The caps cost
  more score than our extra stages did.
- **At a fixed budget, extra stages take calls from the worker.** On the full run, 12 of 29 tasks spent the whole
  150-call budget, and 13 skipped the review lenses because the budget was mostly gone. Running out of calls is the
  largest single cause of lost score.
- **Checks a model writes for itself measure the wrong thing.** In 9 tasks every held check passed; those averaged
  0.20 and none scored above 0.37. The checks covered what the model understood; the grader failed what it
  missed, such as a stricter clause or a register item never filed. Review raised 50 findings and 47 survived the proof gate. Proof shows a defect is real, not that it is
  the one that matters.
- **The model can't grade itself.** The blueprint's predicted score averaged 0.58 against an actual 0.14 (mean
  absolute error 0.44, 24 tasks). Calibration has to come from graded results, not self-assessment.

### 1.1 Failure Breakdown

![Figure 1: failure breakdown](figures/failures.png)

*Figure 1. Left: the 29 dev tasks by outcome and discipline. Right: the main cause of lost score for each task under
0.8, labelled from our own logs (call counts, check results, lens findings), never from grader files.*

One task passed (landscape sheet revision, 0.83). Of the other 28: out of calls 12, own checks passed but answer
wrong 10, no checks written 3, review gaps the fix round didn't close 2, unmeasured (judge timeout) 1. In rubric terms, the out-of-calls group is
stopping early, and the checks-passed group is the wrong code clause or a misread requirement that self-written
checks can't see. Our logs can't tell unit errors or solver failures apart from these, so we don't claim them.

### 1.2 Ablations

All GLM 5.2, one try per task. Disciplines are scored on the 8 tasks every config shares (2 per discipline), so rows
compare like with like; Dev (29) is given where a config ran all 29.

| Config | Dev (29) | Shared (8) | Str (2) | Civ (2) | Elec (2) | Mech (2) | $/task |
|:-|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Baseline: kit plan-verify sample, max reasoning, no caps | — | **0.176** | 0.176 | 0.227 | 0.152 | 0.150 | $6.32 |
| + blueprint, held checks, lenses, proof gate (no caps; 4 tasks) | — | 0.115 | 0.086 | 0.306 | 0.068 | 0.000 | $6.90 |
| + high reasoning, 40k context, 60-call cap | — | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | $1.17 |
| same, 150-call cap, without lenses | — | 0.100 | 0.041 | 0.227 | 0.130 | 0.000 | $2.86 |
| Lean: sample's flow + hard-rule proofs + our caps (6 tasks) | — | 0.095 | 0.000 | 0.250 | 0.068 | 0.000 | $3.03 |
| **Submitted: full pipeline, 150-call cap** | **0.160** | 0.063 | 0.000 | 0.218 | 0.034 | 0.000 | $3.26 |

On all 29 tasks the submitted entry scores Str 0.093 (4), Civ 0.235 (9), Elec 0.169 (9), Mech 0.092 (7). The
shared 8 happen to be harder than average for it.

**Ideas that failed or surprised us.** Prompting the tester for strict checks ("at least as strict as the task's
rules, full element size") didn't lift the clean-check tasks above 0.37. Removing the lenses didn't hurt (0.100 vs
0.063 on the same 8 tasks): the stage we expected to help most paid least for its calls. And on *footing settlement
verification*, five different harnesses all scored exactly 0.306: the same model made the same engineering call each
time, whatever process surrounded it.

## 2. Architecture & Reasoning (25 pts)

![Figure 2: architecture](figures/architecture.png)

*Figure 2. Per task, inside the 6-hour container (top), and offline between dev runs (bottom).*

The design copies an engineering firm (and FlowControl, our code-review tool): scope first, an independent checker,
and only provable findings sent back.

**Control loop.**
1. **Classify** (rules, no model call): discipline, deliverable formats and a risk tier that sets the time shares
   and fix rounds.
2. **Blueprint:** a read-only planner writes a frozen plan with a "done when" list, deliverables, failure modes, the
   checks that would prove the work, and a predicted score.
3. **Tester:** before any work, a second read-only run writes executable Python checks: format, property and
   independent-recalculation checks. The harness holds the scripts and rewrites them before every run, so the worker
   can't weaken them.
4. **Worker:** the only role that can write files.
5. **Verify:** held checks run (a failure is rerun before it counts), then up to five review lenses read the files.
6. **Proof gate:** a finding counts only with a command that fails while the defect is present, or a claim a refuter
   failed to disprove. Proven gaps go back to the worker for up to two fix rounds.

**Tools.** `bash` (120 s per command), `read_file` and `write_file`, plus the task's MCP apps when it has them.
CAD, IFC, spreadsheets and Word files are handled by Python run through `bash` inside the task container. There
are no dedicated parsers or solvers: the model writes its own.

**Context and the 6-hour limit.** Once a prompt passes 40k tokens, the older half of long tool results is cut to
1,000 characters, and any single tool result is capped at 20k. A context-overflow error triggers the same cut and a
retry. Time is shared out per stage: the planner stops at 10–12% of the clock, and the worker hands over with 25–30%
left for checks and fixes. Every step gets a "time is up, answer now" call 240 s before its deadline. A 150-call
budget across all roles caps cost.

**Timeout and cancel recovery.** Rate limits, 5xx errors and dropped connections retry with backoff, capped at the
step's deadline. Each stage fails soft: a failed planner, tester or lens is recorded and the task goes on without
it, while a cancel from the evaluator still propagates. Leaked gpt-oss tool calls written as raw text are parsed
into real calls. Across 51 GLM task runs of our harness no stage failed; the two unmeasured runs were grader
failures, not the harness.

**Offline**, a run ledger feeds calibration (Wilson bounds per discipline and tier) and lessons (from 18 train tasks,
kept only if 11 held-out tasks improve). Both are built and tested; neither earned a change.

### Walkthrough: Roof deck design (structural)

The task: design a steel roof deck, delivering a zoned deck layout, a calculation workbook, a CAD plan, a
constraint register and a design basis, packaged as one zip.

- **Classify:** structural, high tier (six deliverable formats, including CAD and IFC).
- **Blueprint:** a thorough scope. The exact zip contents and sheet columns, a design-basis table of every governing
  load and seismic parameter, the snow-drift cases at each obstruction, one governing scenario per zone, and a
  diaphragm sheet for each lateral case. Predicted score: 0.42.
- **Tester:** eight checks: package and headers, zones covering the grid without overlap, design-basis values traced
  to the documents, drift bands, demand ≤ capacity recomputed independently, diaphragm cases, quantities, DXF layers.
- **Work:** 132 of 150 calls in 41 minutes. **All eight checks passed on the first try**, so the harness skipped the
  lenses (budget mostly used) and ran no fix round. It left 5.3 of the 6 hours unused.
- **Score: 0.186.**

**Compared with a licensed engineer.** On structure the harness worked like a careful engineer: design basis before
sizing, demand against capacity for every zone, drawings in the firm's CAD conventions. It fell short on judgment. An engineer would ask
which load combination and which code edition actually govern, whether a drift case was missed, and whether a deck
gage the checks accept is one the supplier stocks. Our checks confirmed the workbook agreed with itself; the grader
asked whether the engineering was right. With 5 hours left, nothing asked for a second look once checks passed. The
skill that separates passes from failures here is reading code tables correctly, not producing well-formed files.

## 3. Cross-Model Generalizability (15 pts)

| model_api | Baseline (sample) | Yours | Delta | Tokens in / out / cached per task | $/task |
|:-|:-:|:-:|:-:|:-:|:-:|
| google-cloud/glm-5.2 | 0.176 (8) | 0.063 (8); 0.160 (29) | −0.113 on 8 | 8.4M / 251k / 7.6M | $3.26 |
| google-cloud/gpt-oss-120b | not run | 0.016 (8); 0.018 (29) | — | 3.8M / 198k / 1.0M | $0.41 |

The entry ran unchanged on both families (GLM from Zhipu, gpt-oss from OpenAI). We skipped the gpt-oss baseline to
save credit. gpt-oss is about 8 times cheaper and scores close to zero.

**What helped both:** the reliability layer. gpt-oss sometimes writes tool calls as raw `<|channel|>` text. With
those parsed into real calls it finished all 29 tasks; in two a stage failed and the task carried on without it.
Soft-failing stages, retries and context cuts worked the same on both.

**What helped neither:** the score layer. No stage turned a weaker model into one that can do the engineering.
Process transfers across models; capability doesn't.

## 4. Efficiency & Scaling (20 pts)

![Figure 3: score vs cost](figures/score_vs_cost.png)

*Figure 3. Score against model cost per task on the 8 shared tasks: one dot per task, one circle per config.*

**Scaling with calls and reasoning.** On the shared tasks, score rises with spend, and we found no plateau: $1.17
(60 calls) gives 0.000, about $3 (150 calls, high reasoning) gives 0.06–0.10, and about $6.30 (no cap, max
reasoning) gives 0.176. Output tokens agree: the sample spends 401k per task, our entry 251k.

**The 6-hour limit** was rarely the binding constraint for GLM. The entry averaged 81 minutes per task; one task
used nearly all 6 hours, and the next longest about 3. The call cap, not the clock, ended most runs. That is a cost
choice: uncapped runs cost about $7 per task on GLM.

**For Stage 2's frontier** our entry sits at the cheap end, 0.160 at $3.26. The headroom is more calls and
reasoning for the worker, not more roles. Next: lift the cap, restore max reasoning, keep the reliability layer, and
build checks from the task's own "must" and "shall" statements.

## 5. Reproducibility (15 pts)

- **`kit artifacts`** passes on this SHA: 23 of 29 tasks usable. 5 are empty because the harness wrote no
  deliverable, so they score 0. 1 is missing: fire-test-validation-memo, whose judge timed out on all three
  gradings, so it was never exported and counts 0. The one warning names files changed after the run: docs,
  figures, ledger and tests only, no harness code.
- **`kit check`** was not rerun on the final SHA. Its smoke stages call the model, and our Vertex trial credit was
  used up by then. The harness code is the code that produced `artifacts/` (commit 24ecd66).
- **Judge.** Dev scores use **GLM 5.2 as the LLM judge** (`JUDGE_MODEL=glm-5.2`), not a frontier model, because our
  trial project couldn't call Claude or Gemini. Absolute numbers will move under the official judge. One try per
  task, so differences under about 0.05 are noise.
- **Fair play.** No task names, answers or values in code, prompts or lessons; the harness never reads grading
  scripts, reference files or `artifacts/`.
- **Reproduce.** From the PLE kit: `uv run python eval/run.py ../project-engineer`. `experiments/ledger.jsonl`
  holds every row behind these tables; `experiments/figures.py` redraws the figures, and `experiments/failures.json`
  holds the failure labels.
