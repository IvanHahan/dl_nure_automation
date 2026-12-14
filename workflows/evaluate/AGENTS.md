# Evaluate — ICM pipeline

Grade ХНУРЕ DL lab submissions: prepare → judge → publish to Moodle.

## Where things live

| Path | What it holds |
|---|---|
| `stages/` | pipeline in order (`01_prepare` → `02_judge` → `03_publish`) |
| `_shared/` | factory pointers (guidelines, CLI, lateness rules) |
| `_templates/` | blank run-record starters |
| `../../local/evaluate/` | product: batch queues and per-submission run records (gitignored) |
| `../../src/nure_dl/` | CLI that stages call (unchanged) |
| `../../guidelines/` | rubrics (unchanged) |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| `/evaluate` new scope (not resume) | [01_prepare](stages/01_prepare/CONTEXT.md) | stage check |
| prepare passed for an id | [02_judge](stages/02_judge/CONTEXT.md) | stage check |
| judge passed and **not** `--review` | [03_publish](stages/03_publish/CONTEXT.md) | stage check |
| judge passed and `--review` | stop; `review_status=awaiting_review` under `local/evaluate/runs/<id>/` | wait for `/evaluate resume` |
| later auto `/evaluate` hits `awaiting_review` or `publishing` | skip — do not overwrite | continue other ids |
| `review_status=superseded` (confirmed content mismatch) | allow prepare; archive old receipts / reset Moodle outcomes | new prepare/judge |
| identity `inconclusive`, or grade/comment `uncertain`/`attempting` | keep draft; resume later — **not** superseded; keep attempt state until final check; reconcile before re-POST | [03_publish](stages/03_publish/CONTEXT.md) via `resume` |
| ambiguous grade authorship | park for instructor; confirm→comment or close without feedback | [03_publish](stages/03_publish/CONTEXT.md) §Ambiguous authorship |
| `/evaluate resume` / `publish` [id…] | [03_publish](stages/03_publish/CONTEXT.md) only — **do not** re-run prepare/judge; `regrade` comes from `publish.json` | stage check |
| comment-only retry (grade ok, comment fail) | [03_publish](stages/03_publish/CONTEXT.md) via `resume` | stage check |
| asked for status | scan `local/evaluate/batches/*/queue.md` and `local/evaluate/runs/*/publish.json` | report what exists |

## Modes

- **Default (auto):** after `02_judge` check, continue to `03_publish` without asking.
- **`--review`:** after `02_judge`, stop. Publish only via `/evaluate resume [id…]` (preserves edited `result.json` / `publish.json`).
- **`resume` / `publish`:** never regenerates the verdict; only publishes pending runs.

## The one rule

Nothing moves to the next stage until the last one's check passes.
