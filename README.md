# Project Engineer

An agent harness for Google's [Physical-Engineering's Last Exam](https://github.com/google-research/ple) (PLE) competition.

It starts from the official `plan-verify` sample (baseline A) and adds, one measured step at a time:

| Step | Adds |
|---|---|
| A | Baseline: the `plan-verify` sample as shipped |
| B | Rule-based task classifier, a frozen per-task blueprint, and the task's MCP tools (documents, spreadsheets, email, CAD) |
| C | Review lenses with a proof rule, property and differential checks |
| E | Calibrated budgets and an earned early stop |
| F | Lessons replayed on held-out dev tasks |

`taskbridge.py` is the official protocol implementation, copied unchanged. `engineer/mcp.py` is ported from the `custom-openai` sample: small tool catalogs become direct function tools, large ones sit behind `mcp_find` and `mcp_call`, and the planner and verifier get every tool except those that declare a change (`readOnlyHint: false`, `destructiveHint: true`) or are named for one (`send_`, `create_`, `update_` and the like).

## Results

The Kaggle writeup is [`docs/writeup.md`](docs/writeup.md), and its figures are in `docs/figures/`. The entry scores
0.166 on the 29 dev tasks at $3.28 per task (GLM 5.2, with GLM 5.2 as judge). On the 8 tasks every variant shares,
the kit's plan-verify sample scores higher (0.176 at $6.32 against 0.072 at $2.92). The ablations trace the gap to
compute: call caps and reasoning effort cost more score than the extra stages added. Every row behind these numbers
is in `experiments/ledger.jsonl`, with per-task failure causes in `experiments/failures.json`.

## Layout

The entry sits next to a clone of `google-research/ple`:

```
ple-workspace/
  ple/                 # official benchmark repo: kit, eval, sample submissions
  project-engineer/    # this repo: the entry
```

In this repo, `serve.py` is the entry the evaluator starts, `harness.py` holds the per-task pipeline, `engineer/` its parts (classifier, blueprint, checks, review lenses, calibration, lessons, MCP), and `experiments/` the offline tools (ledger, calibration, lessons).

## Run

From `ple/`, with Docker, uv, Harbor 0.20.0 and a model proxy (see the PLE README):

```sh
uv run python -m kit check ../project-engineer --env-file local.env
uv run python eval/run.py ../project-engineer --env-file local.env --tasks <id,id>
```

## Develop

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt pytest==8.4.1
.venv/bin/python -m pytest -q
```

## Run ledger

The harness prints `PE <kind> {json}` lines to `serve.log` (classification, blueprint with its predicted score, verifier verdicts). After each dev run:

```sh
python experiments/ledger.py add ../ple/runs/<run> --label B --dev-set ../ple/eval/dev_set.yaml
python experiments/ledger.py summary
```

`summary` gives each label's mean, scores by discipline, the spread between repeated runs (a step's gain below it is noise) and the error of the blueprint's predicted scores.

## Calibration

`experiments/calibrate.py` grades the harness against its ledger rows, per discipline, rule tier and model:

```sh
python experiments/calibrate.py --label E            # print the table
python experiments/calibrate.py --label E --write    # write engineer/calibration.json; commit it to apply
```

A group whose blueprint predictions run high gets one tier more budget. A group earns skipping the review lenses, when every held check passes in round 1, only once the Wilson upper bound on its bad rate (a low score, or a lens proving a gap anyway) is at most 0.2. Without a committed table the harness behaves as in step C.

## Lessons

`engineer/lessons.json` holds general rules learned from failures; the harness adds those for the task's discipline (up to 8) to the worker's brief and the lenses' context. A lesson is accepted only from a held-out replay:

```sh
python experiments/lessons.py split --dev-set ../ple/eval/dev_set.yaml        # train and held-out task ids
python experiments/lessons.py failures --label E --dev-set ...                # draft lessons from these only
python experiments/lessons.py check --dev-set ...                             # no task names or specific values
python experiments/lessons.py replay --base E --with F1 --dev-set ... --stamp <id>
```

Draft a lesson from train-split failures, add it on a branch, run the held-out tasks (`eval/run.py --tasks`), and keep it only when the held-out mean rises by more than the run-to-run noise and no discipline falls by more than 0.1.

## Fair play

Rules and lessons use general engineering vocabulary and file types, never task names. The harness never reads grading scripts, reference files or `artifacts/`, and calls only the model in `submission.yaml`.

## License

Apache 2.0. Based on the PLE sample submissions, Copyright 2026 Google LLC.
