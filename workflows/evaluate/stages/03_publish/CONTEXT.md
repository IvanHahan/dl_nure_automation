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

1. Read `result.json`, `publish.json`, and `prepare.json`. Keep `review_status` as `awaiting_review` until validation passes. If `review_status` is already `superseded`, stop (`fail: superseded submission`) — prepare a new run for the replacement instead.
2. **Revalidate edited verdicts** before any Moodle write:
   - `result.json` `score` must equal `publish.json` `final_score`.
   - `final_score` must be ≤ `max_grade` (re-run `grade-cap` if unsure).
   - If any task is INCORRECT or deductions require feedback, `proposed_comment` must be non-empty in both files.
   - On failure, stop with `fail: invalid edited verdict`, leave `review_status=awaiting_review`.
3. After validation passes, set `review_status` to **`publishing`** and write `publish.json` (even on comment-only resume when grade is already `ok`). Clear `review_status` to `null` when the run is complete: durable `moodle_grade` is `ok` or `blocked`, **and** `moodle_comment` is `ok` or `skipped`. Confirmed content **mismatch** → `superseded`. Inconclusive identity → keep `publishing` (resumable).
4. **Reconcile uncertain score** (if `moodle_grade.status` is `uncertain`). Order matters:
   1. Live content identity (step 5). On `mismatch` → `superseded` / stop. On `inconclusive` → keep `uncertain` + `publishing`, stop (retry later).
   2. `python -m nure_dl grade-status <id>`.
   3. Only if identity **matched** and Moodle grade equals `posted`/`final_score` and `needs_grading` is false → set `ok`, clear `review_status`, continue at comment. Do not call `-s`.
   4. Otherwise keep `uncertain`/`pending` + `publishing` (do not complete or purge).
5. **Live content identity** (before any new `--score`, and before accepting uncertain reconciliation):

   ```bash
   .venv/bin/python -m nure_dl submission-identity <id> --sha256 <prepare.content_sha256>
   ```

   Read **`verdict`** (not only `matched`):
   - `matched` (exit 0) — proceed.
   - `mismatch` (exit 1) — confirmed replacement: set `review_status=superseded`, write `publish.json`, stop with `fail: superseded submission`.
   - `inconclusive` (exit 2) — could not find/download live file or lookup failed: leave `review_status=publishing` (or `awaiting_review` if not yet publishing), stop with `fail: identity inconclusive`. **Do not** mark superseded; resume later.
   - Missing `content_sha256` → `fail: missing content hash`. Missing local index → `fail: missing local submission`.
6. **Eligibility for a new `--score`.** If `moodle_grade.status` is already `ok`, skip to comment (step 8).
   - If `needs_grading: false` and not `regrade` → `blocked`, clear `review_status`, stop.
   - Transient failures before durable outcomes leave `publishing`.
7. **Retain local until comment is done.** While `proposed_comment` is non-empty and `moodle_comment` is not `ok`/`skipped`, every `-s` **must** use `--keep-local`.
8. **Grade (split from comment).** If already `ok`, skip. Otherwise:

   ```bash
   .venv/bin/python -m nure_dl grade <id> --save <result.json> -s FINAL_SCORE --keep-local
   ```

   - Exit 0 + `moodle_grade_status: ok` → record `ok` (value from `moodle_grade`), write `publish.json`, then comment. Keep `review_status=publishing` until comment is `ok`/`skipped` (or clear now only if comment will be `skipped`).
   - Exit nonzero + `moodle_grade_status: uncertain` → record `uncertain` with `posted` / error, keep `publishing`, **stop** (no comment, no purge). Resume at step 4.
   - Other failure → `fail`, keep `publishing`, stop.
9. **Reconcile uncertain comment** (if `moodle_comment.status` is `uncertain` **and** `known_ids` is present — including `[]`). Write `comment.txt` if missing. Use `known_ids` and `author_userid` from the uncertain receipt (POST may have saved). If `known_ids` is `null` (pre-POST snapshot never succeeded), skip reconcile and go to step 10 for a fresh snapshot + POST.

   ```bash
   .venv/bin/python -m nure_dl grade <id> \
     --comment-file local/evaluate/runs/<id>/comment.txt \
     --check-comment \
     --known-comment-ids <comma-separated known_ids> \
     --comment-author-userid <author_userid>
   ```

   Lookup matches only a **new** comment id (not in `known_ids`) from that author whose rendered Moodle HTML normalizes to the submitted plain text — not an older identical comment from a prior attempt.
   - Exit 0 + `moodle_comment_status: ok` → record `ok` with `id`, set `review_status` to `null`, write `publish.json`, continue cleanup. Do **not** post again.
   - Exit 1 + `missing` → comment never landed; continue at step 10 to post.
   - Exit 2 + `uncertain` → keep `uncertain` + `publishing`, stop (retry lookup later).
10. **Comment.** If `proposed_comment` is null/empty, set `moodle_comment.status` to `skipped`, set `review_status` to `null`, write `publish.json`. If already `ok`, skip (ensure `review_status` is `null`). Otherwise write `local/evaluate/runs/<id>/comment.txt` and:

    ```bash
    .venv/bin/python -m nure_dl grade <id> --comment-file local/evaluate/runs/<id>/comment.txt
    ```

    (no `-s`). Outcomes:
    - Exit 0 + `moodle_comment_status: ok` → `{ "status": "ok", "id": <moodle_comment_id>, "error": null }`, set `review_status` to `null`.
    - Exit 2 + `uncertain` → record `uncertain` with `posted`, `known_ids` (list, possibly empty), `author_userid`, and `error`; leave `moodle_grade` as `ok`; keep local; keep `publishing`; write `publish.json`; **stop**. Resume at step 9 (check before re-post).
    - Exit 1 + `fail` with pre-POST snapshot error → **no comment was sent**. Record `fail` with `known_ids: null`; keep `publishing`; retry this step later (fresh snapshot). Do **not** treat as uncertain / do not `--check-comment` with empty ids.
    - Other failure → `fail` with `error`, keep grade `ok` and local, stop.
11. Write `publish.json` after each outcome change. Always keep `local/evaluate/runs/<id>/`.
12. **Cleanup after full success.** When `moodle_grade` is `ok` and `moodle_comment` is `ok` or `skipped`, purge downloads + dump if still present:

    ```bash
    .venv/bin/python -c "from nure_dl.clean import purge_local_submission; from nure_dl.settings import load_settings; purge_local_submission(load_settings().output_dir, '<id>')"
    ```

    Do **not** purge while comment is `pending`/`fail`/`uncertain`, grade is `uncertain`, or `review_status` is `awaiting_review` / `publishing`.
13. Resume: grade/comment `uncertain`, comment fail, `publishing` with pending score, or `identity inconclusive` → `/evaluate resume <id>`. Do not publish a `superseded` draft.

## Outputs

- `local/evaluate/runs/<id>/publish.json` — Moodle accounting; `review_status` may be `awaiting_review` | `publishing` | `superseded` | `null`
- Moodle assignment grade (and comment when required)

## Check

`moodle_grade.status` is `ok`, and `moodle_comment.status` is `ok` or `skipped`. Write `local/evaluate/runs/<id>/publish.check.md` with first line `pass` or `fail: <why>`. Uncertain grade → `fail: grade uncertain`. Uncertain comment → `fail: comment uncertain`. Confirmed replacement → `fail: superseded submission`. Inconclusive identity → `fail: identity inconclusive` (draft stays resumable).
