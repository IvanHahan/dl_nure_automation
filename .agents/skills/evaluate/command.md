Evaluate and grade ХНУРЕ DL lab submissions via the ICM pipeline.

Usage: `/evaluate $ARGUMENTS`

## Enter the pipeline

1. Open [`workflows/evaluate/AGENTS.md`](../../../workflows/evaluate/AGENTS.md) and follow its routing table.
2. Choose the route from `$ARGUMENTS` (below). Do **not** start at prepare when the route is resume.
3. Each stage's `CONTEXT.md` is the procedure for that step (CLI commands, outputs, checks).

Invoking `/evaluate` (with or without args) is confirmation to run the resolved pipeline, including Moodle downloads and grades, unless `$ARGUMENTS` contains `--review` / `review` (stop after a passing `02_judge`).

## Resolve scope from `$ARGUMENTS`

Treat tokens case-insensitively. Ukrainian aliases (`лр`, `лабораторна`) count as `lab`.

| Pattern | Meaning |
|---------|---------|
| **empty (default)** | Full pipeline — refresh requiregrading for schedule groups, then every lab that has guidelines. Start at `01_prepare`. |
| `sf-…` / `local-…` | **New** single-id run: start at `01_prepare` (refresh only if missing locally). |
| `lab N` / `лр N` / `лрN` | Refresh, then lab **N** for all on-schedule groups. Start at `01_prepare`. |
| `lab N <group>` | Refresh that group, then lab **N**. Start at `01_prepare`. |
| `<group>` alone | Refresh that group, then **all labs with guidelines**. Start at `01_prepare`. |
| `lab N all` | Same as `lab N`. |
| `tpks …` | Subject override (default **tpks**). |
| `regrade` / `--regrade` | Also process `needs_grading: false`. Start at `01_prepare` (**no** `clean-graded`). |
| `review` / `--review` | Stop after editable verdict (`02_judge`); do not publish until **resume**. |
| `resume` / `publish` [id…] | **Publish only.** Go straight to [`03_publish`](../../../workflows/evaluate/stages/03_publish/CONTEXT.md). Preserve existing `result.json` / `publish.json`. If no ids, resume every run under `local/evaluate/runs/` where `judge.check.md` is `pass` and publish is not fully ok (including comment-fail). |
| `ask` / `--ask` | Only list indexed labs/groups and ask — do **not** download or grade. |

### Resume vs new id

- `/evaluate --review sf-123` → prepare → judge → **stop** (edits allowed on disk).
- `/evaluate resume sf-123` → **only** `03_publish` for that id (eligibility recheck, then Moodle). Never regenerate the verdict.
- `/evaluate sf-123` without `resume` → full prepare/judge again (new run); do not use this to continue a review.

## Final report

After the batch (or when stopping for `--review`), report from `local/evaluate/`:

```
Scope: subject=… mode=auto|review|resume regrade=yes|no
Batch: local/evaluate/batches/<batch_id>/queue.md
Planned: N | Skipped: K | Judged: J | Published: P | Review waiting: R | Failed: F

id | student | group | lab | task_score | final | grade | comment | note
```

Notes: `skipped done`, `skipped not on schedule`, `missing guidelines`, `skipped awaiting review`, `review stop`, `resume`, `comment fail (grade ok)`, `moodle already graded`, `invalid edited verdict`, `grade uncertain`, `comment uncertain`, `grade attempting`, `comment attempting`, `ambiguous grade authorship`, `identity inconclusive`, `superseded submission`, …
