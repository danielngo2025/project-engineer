<!-- Kaggle Writeup. Under 2,000 words. Numbers come from experiments/ledger.jsonl. -->

**Commit:** `4942ad117435e7493057d5d11d33851e057b520f` · **Repo:** https://github.com/danielngo2025/project-engineer · **Model:** `google-cloud/glm-5.2`

# Project Engineer: what process buys a mid-size open model, and what it costs

**Headline.** Our entry runs GLM 5.2 through a six-stage engineering pipeline: blueprint, held checks, proof-gated
review. It scores **0.160 on the 29 dev tasks at $3.26 per task**. The honest finding is that **the kit's own
plan-verify sample beat every variant we built**. On the 8 tasks all variants share, the sample scores 0.176 at $6.32
per task and our entry 0.063 at $2.90. Seven controlled runs show why. At this model's level, score follows compute,
and every stage we added competes with the worker for the same budget. Checks the model writes for itself pass on
wrong work: in 9 tasks every one of our held checks passed, and none of those scored above 0.37.

## 1. The harness (Figure 1)

![Architecture](figures/architecture.png)

The idea comes from how an engineering firm works, and from FlowControl, a tool we built for software change review.
Don't trust one engineer's first draft. Write the scope first, have a checker recompute key numbers, and only send
back findings you can prove. Each task runs through:

1. **Classify** (rules, no model call): discipline, deliverable formats and a risk tier that sets the budget.
2. **Blueprint**: a read-only planner writes a frozen plan with a "done when" list, deliverables, failure modes, the
   checks that would prove the work, and a **predicted score**.
3. **Tester**: before any work, a second read-only run writes executable Python checks: invariants, an independent
   recalculation and format checks. The harness holds the scripts and rewrites them before every run, so the worker
   can't weaken them.
4. **Worker**: the only role that can write files.
5. **Verify**: held checks run (a failure is rerun before it counts), then up to five review lenses read the files.
6. **Proof gate**: a finding counts only with a command that fails while the defect is present, or a claim a refuter
   failed to disprove. Only proven gaps go back to the worker for a fix round.

Offline, a **run ledger** records each task's tier, prediction, checks, findings, score and cost. **Calibration**
(Wilson bounds per discipline and tier) and **lessons** (rules from 18 train tasks, kept only if they raise the
score on the 11 held-out tasks) read the ledger. Both are built and tested. Neither earned a change: the runs never
built enough track record per group, and no lesson cleared the held-out bar.

Engineering for reliability, because Stage 2 counts crashes against the score:

- Every stage fails soft: a failed planner, tester or lens is recorded, and the task goes on without it.
- Leaked gpt-oss tool calls are parsed into real ones.
- Context is shortened before it overflows.
- A per-task call budget (150) caps cost.

Across 51 dev task runs of our harness on GLM no stage failed. The two unmeasured runs were grader failures (a judge
timeout, and a run we stopped), not the harness.

## 2. Insight and failure analysis

![Failure breakdown](figures/failures.png)

**Ablations** (Figure 3; GLM 5.2, one try each; on the 8 shared tasks unless noted):

| Run | What changes | Score | Sample, same tasks | Cost / task |
|---|---|---|---|---|
| **Sample (A)** | plan, work, verify; max reasoning; no caps | **0.176** | — | $6.32 |
| Full / no cap | our pipeline before cost controls (4 tasks) | 0.115 | 0.146 | $6.90 |
| **Full / 150 calls (entry)** | + high reasoning, 40k context, 150-call cap | 0.063 | 0.176 | $2.90 |
| No lenses | entry without review lenses | 0.100 | 0.176 | $2.86 |
| Lean | sample's flow + hard-rule proofs + our caps (6 tasks) | 0.095 | 0.172 | $3.03 |
| Full / 60 calls | entry with a 60-call cap | 0.000 | 0.176 | $1.17 |

Three findings, each from more than one run:

**1. Compute, not structure, sets the score at this level.** Going from 60 to 150 calls takes the entry from 0.000
to 0.063. Removing the cap and restoring max reasoning brings our pipeline to 0.115. The sample spends about $6 on
the worker alone and scores 0.176. Lean (the sample's flow under our caps) scores 0.095, about the same as the full
pipeline under the same caps. So the caps cost more than the stages did.

**2. At a fixed budget, extra stages take calls from the worker.** On the full 29-task run, 12 of 29 tasks spent
the whole 150-call budget, and 13 skipped the lenses because the budget was mostly used. Running out of calls is the
largest single cause of lost score (Figure 2, right). Removing the lenses didn't hurt (0.100 vs 0.063 on the same 8 tasks). The planner
and tester still took their share.

**3. Checks a model writes for itself measure the wrong thing.** In 9 tasks all held checks passed on the first try.
Those tasks averaged 0.20, and none scored above 0.37. The checks covered what the model understood: file exists,
sections in order, a recomputed number. The grader failed what it missed: a stricter clause, a full-size clearance,
a register item never filed. Review raised 50 findings and 47 survived the proof gate. Proof shows a defect is
real, not that it is the one that matters.

**The blueprint's predictions were badly overconfident:** predicted 0.58, actual 0.14 (mean absolute error 0.44
over 24 tasks). The model can't judge its own work on these tasks. This is why calibration has to come from a
ledger of graded results, not from self-assessment.

**Ideas that failed, with numbers:**
- Strict check prompts ("at least as strict as the task's rules, full element size") didn't lift the clean-check
  tasks above 0.37.
- The lean variant with in-worker hard-rule proofs scored 0.095 against the sample's 0.172 on 6 tasks.
- Cutting to 60 calls scored zero on all 8 tasks.

## 3. Engineering reasoning: one task, start to finish

*Footing settlement verification* (civil): write a geotechnical verification memo deciding whether a spread
footing's long-term settlement over clay meets the register item's limits.

- **Classify:** civil, medium tier (56 project files, 264 MCP tools for the project's apps).
- **Blueprint:** a solid scope. The memo template's five sections, a findings section with the settlement working,
  and a disposition stating who must act.
- **Tester:** six checks: valid .docx, header and cc fields, five sections in order, an independent settlement
  recalculation, a property that a value quoted from a drawing must not be recomputed, and a conclusion naming the
  responsible engineer.
- **Work and fix:** after the first pass two checks failed; the proof gate confirmed both; one fix round made all six
  pass. Calls used: 138 of 150, with 5.6 hours of the 6 left.
- **Score: 0.306.** The sample, the uncapped pipeline, the entry, the no-lens run and the lean run all scored
  **exactly 0.306** on this task.

A licensed engineer would do what the harness did on structure: read the brief, use the firm's memo form, recompute
the settlement rather than trust the consultant. The difference is in judgment that no stage supplied: which code
clause governs the limit, whether the settlement model's inputs match the boring logs, and what the reviewer is
entitled to conclude. Five different harnesses produced the same score because the same model made the same
engineering call each time. Our checks verified the memo was well formed and internally consistent. The score
depended on whether the engineering conclusion was right. Process can catch a missing section; it can't supply a
judgment the model doesn't have.

## 4. Cross-model generalizability

| Model | Harness | Tasks | Score | Cost / task | Output tokens / task |
|---|---|---|---|---|---|
| GLM 5.2 | Sample (A) | 8 | 0.176 | $6.32 | 401k |
| GLM 5.2 | Entry | 29 | 0.160 | $3.26 | 251k |
| gpt-oss 120B | Entry | 29 | 0.018 | $0.41 | 198k |

The entry ran unchanged on both models. gpt-oss is about 8 times cheaper per task and scores close to zero. On the 8
shared tasks it reached 0.016 against GLM's 0.063 with the same harness. The reliability layer did generalize:
gpt-oss sometimes writes its tool calls as raw `<|channel|>` text. We parse those into real calls. With that in
place it finished all 29 tasks; in two of them a stage failed, and the task carried on without it. The score layer didn't: no stage turns a weaker model into one that
can do the engineering. Process transfers across models; capability doesn't.

## 5. Efficiency and scaling

![Score vs cost](figures/score_vs_cost.png)

On the shared tasks, score rises with spend and we haven't found the plateau: $1.17 gives 0.000, about $3 gives
0.06–0.10, about $6.30 gives 0.176. The steepest gain is from 60 to 150 calls. The best result per dollar is the
sample at max reasoning, at about twice our entry's cost. For Stage 2's score-cost frontier our entry sits at the
cheap end: 0.160 on all 29 tasks at $3.26. The headroom is in giving the worker more calls and reasoning, not more
roles.

**What we would do next.** Restore max reasoning and lift the call cap, so the worker has the sample's budget. Keep
the reliability layer. Replace self-written checks with a check list taken straight from the task's own "must" and
"shall" statements. Bring back stages only where the ledger shows they pay for their calls.

## Setup and fair play

- **Model and judge.** All dev scores use `google-cloud/glm-5.2` through `kit/model_proxy` on Vertex AI, with
  **GLM 5.2 as the LLM judge** (`JUDGE_MODEL=glm-5.2`), not Claude Opus 5.5. Our trial project couldn't call Claude
  or Gemini. Organizers re-score `artifacts/` with the official judge, so absolute numbers will move; comparisons
  between runs use the same judge. Each run is one try per task, so differences under about 0.05 are within noise.
- **Fair play.** No task names, answers or values in code, prompts or lessons (a guard rejects lessons that name a
  task or carry a specific value). The harness never reads grading scripts, reference files or `artifacts/`. Failure
  causes were labelled from our own logs: call counts, check results and lens findings.
- **Reproduce.** From the PLE kit: `uv run python eval/run.py ../project-engineer`. Ledger, figures, calibration and
  lessons tools are in `experiments/`; `experiments/ledger.jsonl` holds every row behind these tables.
