# Project Engineer

An agent harness for Google's [Physical-Engineering's Last Exam](https://github.com/google-research/ple) (PLE) competition.

It starts from the official `plan-verify` sample (baseline A) and adds, one measured step at a time:

| Step | Adds |
|---|---|
| A | Baseline: the `plan-verify` sample as shipped |
| B | Rule-based task classifier, a frozen per-task blueprint, and the task's MCP tools (documents, spreadsheets, email, CAD) |
| C | Review lenses with a proof rule, property and differential checks |
| D | Targeted repair |
| E | Calibrated budgets and an earned early stop |
| F | Lessons replayed on held-out dev tasks |

`taskbridge.py` is the official protocol implementation, copied unchanged. `engineer/mcp.py` is ported from the `custom-openai` sample: small tool catalogs become direct function tools, large ones sit behind `mcp_find` and `mcp_call`, and the planner and verifier get every tool except those that declare a change (`readOnlyHint: false`, `destructiveHint: true`) or are named for one (`send_`, `create_`, `update_` and the like).

## Layout

The entry sits next to a clone of `google-research/ple`:

```
ple-workspace/
  ple/                 # official benchmark repo: kit, eval, sample submissions
  project-engineer/    # this repo: the entry
```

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

## Fair play

Rules and lessons use general engineering vocabulary and file types, never task names. The harness never reads grading scripts, reference files or `artifacts/`, and calls only the model in `submission.yaml`.

## License

Apache 2.0. Based on the PLE sample submissions, Copyright 2026 Google LLC.
