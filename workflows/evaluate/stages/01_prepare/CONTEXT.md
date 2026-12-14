# 01_prepare — Scope queue and dumps

One job: resolve `/evaluate` scope into a batch queue, then for each id check Moodle status, schedule ownership, held-on date, dump, and rubric path (or record a skip).

## Inputs

- Working (this run): `/evaluate` `$ARGUMENTS` (scope tokens; optional `--review` / `regrade`)
- Working (this run): `downloads/submissions.json` after any refresh
- Working (this run): `../../../../local/evaluate/runs/*/publish.json` (protection / skip signals)
- Reference (every run): `../../_shared/factory.md`
- Reference (every run): `../../../../local/schedule/parsed.json` (run `python -m nure_dl schedule-parse` if missing)

Do NOT load: judgment guidelines bodies, prior `result.json` files (except `review_status` / comment protection from `publish.json`).

**Skip this stage entirely** when `$ARGUMENTS` is a `resume` / `publish` route (see pipeline `AGENTS.md`).

## Process

1. Parse scope like the former `/evaluate` driver (empty = full pipeline; `lab N`; group; `sf-…` / `local-…`; `regrade`; `ask` lists only). Reject mixing `resume` here — that route belongs to `03_publish` only.
2. From repo root, when the scope needs Moodle sync:
   - **Without `regrade`:** clean then refresh (optional `--group`):

     ```bash
     .venv/bin/python -m nure_dl clean-graded
     .venv/bin/python -m nure_dl refresh
     ```

     Protection is **on by default** (`--protect-evaluate-runs`): keeps ids whose `publish.json` has `review_status` in `awaiting_review`|`publishing`, or `moodle_comment.status` in `pending`|`fail`, or an unreadable receipt. Use `--no-protect-evaluate-runs` only when intentionally wiping those locals.
   - **With `regrade`:** `refresh` only — **do not** run `clean-graded`. Already-graded locals must stay indexed.
   - Skip refresh for a single already-indexed id that is not part of a lab/group refresh scope.
3. Build the candidate id list from `python -m nure_dl submissions --json`. Keep on-schedule groups and labs that have `guidelines/<subject>/labs/lab-N/guidelines.md`. Dedupe docx/pdf (prefer `.docx`). With `regrade`, also keep indexed ids for the scope even when Moodle already shows graded.
4. **Skip drafts awaiting review or mid-publish** unless this is `/evaluate resume`. If `publish.json` `review_status` is `awaiting_review` or `publishing`, record `skipped awaiting review` / `skipped publishing` on the queue and do **not** re-prepare or re-judge (preserves instructor edits; continue only via `/evaluate resume <id>`).
5. Create `local/evaluate/batches/<batch_id>/queue.md` listing every selected id and skip reasons for the rest.
6. For each selected id, from repo root:
   1. `python -m nure_dl grade-status <id>` — skip when `needs_grading: false` unless `regrade`.
   2. `python -m nure_dl held-date <id>` — skip when off-schedule / missing (`skipped not on schedule`).
   3. `python -m nure_dl grade <id>` — dump under `downloads/_grade_dumps/`.
   4. Resolve `guidelines/<subject>/labs/lab-N/guidelines.md` from lab title; skip if missing.
7. Write `local/evaluate/runs/<id>/prepare.json` including `moodle_file_id`, `moodle_user_id`, and `assign_id` from the submissions index (needed so publish can detect a newer Moodle upload during review). When seeding a new `publish.json` later in judge, set `"regrade": true` if this batch carries `regrade`; otherwise `false`.
8. Continue other ids when one fails; record errors on the queue.

## Outputs

- `local/evaluate/batches/<batch_id>/queue.md` — planned ids + skips
- `local/evaluate/runs/<id>/prepare.json` — per ready submission

## Check

For each id that should be judged: `prepare.json` exists and names an existing dump `text.txt` and a guidelines path. Write `local/evaluate/runs/<id>/prepare.check.md` with first line `pass` or `fail: <why>`. Batch check: queue lists every candidate exactly once as planned or skipped.
