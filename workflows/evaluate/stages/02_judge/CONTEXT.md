# 02_judge — Editable verdict and proposal

One job: apply the lab guidelines to the dump and write an editable `result.json` plus the proposed Moodle score and comment.

## Inputs

- Working (this run): `../../../../local/evaluate/runs/<id>/prepare.json` (and `prepare.check.md` = pass)
- Working (this run): dump `text.txt` + scheme/FSM images from the prepare record (skip waveforms)
- Reference (every run): guidelines path from `prepare.json`
- Reference (every run): `../../_shared/factory.md`
- Template: `../../_templates/submission-run/result.json`

Do NOT load: Moodle session details, other students' runs, publish outcomes (except when preserving `regrade` / existing Moodle receipts).

**Skip this stage** on `/evaluate resume` / `publish` — never regenerate `result.json` over instructor edits.

## Process

1. If `prepare.json` or dump text is missing, stop and say which.
2. `Read` the guidelines file named in prepare. Do not invent a scale when the file is missing (should have been skipped in 01).
3. Per task in the guidelines: CORRECT / INCORRECT + one-line reason (diagram/code missing, mismatch, lab-specific notes).
4. Compute **task_score** from the lab grading table; apply shared deductions when the lab says so.
5. Run `python -m nure_dl grade-cap <id> --score TASK_SCORE`. Use `final_score` as the proposed Moodle score.
6. Write `local/evaluate/runs/<id>/result.json` (`summary`, `score` = final_score, `tasks`, `proposed_comment`). Comment is required when anything is INCORRECT or deducted; otherwise `proposed_comment` may be null.
7. Write / update `local/evaluate/runs/<id>/publish.json` from `_templates/submission-run/publish.json`:
   - Set cap fields, `proposed_comment`, `submission_id`.
   - Set `regrade` to **true** if this `/evaluate` carried `regrade` / `--regrade`; otherwise false (persist across `--review` and later `resume`).
   - If `prepare.json` has `receipts_reset: true`, or there is no existing `publish.json`, write a **fresh** publish record with `moodle_grade` / `moodle_comment` both `pending` (replacement must not inherit an old `ok` score).
   - Otherwise leave `moodle_grade` / `moodle_comment` as `pending` on a first judge, and do **not** reset outcomes already `ok` / `fail` / `uncertain` / `attempting` unless this is a deliberate full regrade that clears them on purpose.
   - If the invocation includes `--review`, set `review_status` to `awaiting_review`. Otherwise set `review_status` to `null` (auto path will publish next).
8. Automatic batches must treat `review_status=awaiting_review` as sticky until `/evaluate resume` (see `01_prepare` skip rule).

## Outputs

- `local/evaluate/runs/<id>/result.json` — editable verdict (human may change before publish)
- `local/evaluate/runs/<id>/publish.json` — proposal + `regrade` + `review_status`; Moodle outcomes pending unless preserved

## Check

Confirm `result.json` matches the guidelines and that `score` equals the capped final. Write `local/evaluate/runs/<id>/judge.check.md` with first line `pass` or `fail: <why>`.

**`--review`:** after a pass, ensure `review_status=awaiting_review`, then **stop**. Do not enter `03_publish`. Resume only with `/evaluate resume [id…]`. Edit `result.json` / `publish.json` in place if correcting the proposal (keep `regrade` unchanged).
