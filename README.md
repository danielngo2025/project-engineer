# Project Engineer

An agent harness for Google's [Physical-Engineering's Last Exam](https://github.com/google-research/ple) (PLE) competition.

It starts from the official `plan-verify` sample (baseline A) and adds, one measured step at a time:

| Step | Adds |
|---|---|
| A | Baseline: the `plan-verify` sample as shipped |
| B | Rule-based task classifier and a frozen per-task blueprint |
| C | Review lenses with a proof rule, property and differential checks |
| D | Targeted repair |
| E | Calibrated budgets and an earned early stop |
| F | Lessons replayed on held-out dev tasks |

`taskbridge.py` is the official protocol implementation, copied unchanged.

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

## License

Apache 2.0. Based on the PLE sample submissions, Copyright 2026 Google LLC.
