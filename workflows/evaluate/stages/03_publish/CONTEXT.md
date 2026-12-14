# 03_publish — Moodle score and comment

One job: write the approved score and optional comment to Moodle, recording grade and comment outcomes separately so a failed comment can resume without reposting the score.

## Inputs

- Working (this run): `../../../../local/evaluate/runs/<id>/result.json`
- Working (this run): `../../../../local/evaluate/runs/<id>/publish.json`
- Working (this run): `../../../../local/evaluate/runs/<id>/prepare.json` (identity captured at prepare)
- Working (this run): `../../../../local/evaluate/runs/<id>/judge.check.md` (must be `pass`, or human resumed after `--review`)
- Working (this run): indexed submission under `downloads/` (retain until comment succeeds — see below)
- Reference (every run): `../../_shared/factory.md`

Do NOT load: other ids' judgments. Do not re-run prepare/judge on `resume`.

## Process

1. Read `result.json`, `publish.json`, and `prepare.json`. Keep `review_status` as `awaiting_review` until validation passes.
2. **Revalidate edited verdicts** before any Moodle write (original `judge.check.md` may predate edits):
   - `result.json` `score` must equal `publish.json` `final_score` (if the human changed one, update the other deliberately or stop).
   - `final_score` must be ≤ `max_grade` from the publish record (re-run `grade-cap` if unsure).
   - If any task is INCORRECT or the summary implies deductions that require feedback, `proposed_comment` must be non-empty in both files.
   - On failure, stop with `fail: invalid edited verdict`, leave `review_status=awaiting_review`, and do not POST.
3. After validation passes, set `review_status` to **`publishing`** (not `null`) and write `publish.json`. Auto batches and `clean-graded` protect `publishing` the same as `awaiting_review`. Clear to `null` only after `moodle_grade.status` is `ok` (or `blocked` with a durable reason) — never after a transient eligibility/score failure.
4. **Live submission identity** (before any new `--score`). Confirm the Moodle attempt is still the one prepare/judge reviewed:
   - Require a local index row for this id (else `fail: missing local submission`).
   - Run `python -m nure_dl grade-status <id>` and read **`live_moodle_file_ids`** (from the live requiregrading table, not only the local index).
   - Let `expected` be `prepare.json` `moodle_file_id` (fallback: file id embedded in `submission_id` when it is `sf-<id>`).
   - If `live_moodle_file_ids` is non-empty and `expected` is **not** in that set → **stop** with `fail: superseded submission` (student replaced the file during review). Do not POST the old verdict.
   - If `live_moodle_file_ids` is empty while `needs_grading` is true → **stop** with `fail: live attempt unknown` (cannot verify identity).
   - **`resubmitted: true` alone is not a reject.** It only means Moodle labeled the queue row that way; still accept when `expected` is present in `live_moodle_file_ids` (ordinary grading of that corrected attempt).
5. **Eligibility for a new `--score`.** If `moodle_grade.status` is already `ok`, skip to comment (step 7).
   - Otherwise, if `needs_grading: false` and `publish.json` `regrade` is not `true`, set `moodle_grade.status` to `blocked` with error `moodle already graded`, set `review_status` to `null`, write `publish.json`, and stop (do not call `-s`).
   - On transient failures before a durable grade/blocked outcome, leave `review_status=publishing` so resume can retry without auto re-judge.
6. **Retain local until comment is done.** While `proposed_comment` is non-empty and `moodle_comment` is not yet `ok` or `skipped`, every `-s` call **must** use `--keep-local`. `clean-graded` protects evaluate runs by default.
7. **Grade (split from comment).** If `moodle_grade.status` is already `ok`, skip this step. Otherwise run score **alone** first:

   ```bash
   .venv/bin/python -m nure_dl grade <id> --save <result.json> -s FINAL_SCORE --keep-local
   ```

   - If CLI prints `moodle_grade: …`, **immediately** set `moodle_grade` to `{ "status": "ok", "value": <stored>, "error": null }`, set `review_status` to `null`, and write `publish.json` **before** any comment attempt.
   - If the score command fails before that line, set `moodle_grade.status` to `fail` with `error`, keep `review_status=publishing`, write `publish.json`, and stop.
8. **Comment.** If `proposed_comment` is null/empty, set `moodle_comment.status` to `skipped`. If already `ok`, skip. Otherwise:

   ```bash
   .venv/bin/python -m nure_dl grade <id> --comment-file <run>/comment.txt
   ```

   (no `-s`). On success store comment `id` and set `status` to `ok`. On failure set `status` to `fail` with `error`, leave `moodle_grade` as `ok`, keep the local submission, write `publish.json`, and stop.
9. Write updated `publish.json` after each outcome change. Always keep `local/evaluate/runs/<id>/`.
10. **Cleanup after full success.** When `moodle_grade` is `ok` and `moodle_comment` is `ok` or `skipped`, purge downloads + dump if still present:

   ```bash
   .venv/bin/python -c "from nure_dl.clean import purge_local_submission; from nure_dl.settings import load_settings; purge_local_submission(load_settings().output_dir, '<id>')"
   ```

    Do **not** purge while comment is `pending` or `fail`, or while `review_status` is `awaiting_review` / `publishing`.
11. Resume rule: grade `ok` + comment `fail`, or `review_status=publishing` with grade still pending/fail → `/evaluate resume <id>` → this stage only.

## Outputs

- `local/evaluate/runs/<id>/publish.json` — final Moodle accounting (`regrade` retained)
- Moodle assignment grade (and comment when required)

## Check

`moodle_grade.status` is `ok`, and `moodle_comment.status` is `ok` or `skipped`. Write `local/evaluate/runs/<id>/publish.check.md` with first line `pass` or `fail: <why>`. Comment failure → `fail: comment`. Blocked already-graded → `fail: moodle already graded`. Invalid edits → `fail: invalid edited verdict` (`awaiting_review`). Different live file than prepare → `fail: superseded submission`.
