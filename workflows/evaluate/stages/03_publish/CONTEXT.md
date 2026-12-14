# 03_publish — Moodle score and comment

One job: write the approved score and optional comment to Moodle, recording grade and comment outcomes separately so a failed comment can resume without reposting the score.

**Durable-write rule:** never call Moodle until `publish.json` records the intended attempt (`status: attempting` plus reconciliation fields). If the process dies after Moodle accepts the write but before the outcome is updated, resume reconciles that unfinished attempt — it must not treat the write as never started.

**Atomic receipts:** every `publish.json` update must use same-directory temp + replace (never truncate in place). Prefer:

```bash
.venv/bin/python -c "from pathlib import Path; from nure_dl.atomic_json import write_json_atomic; write_json_atomic(Path('local/evaluate/runs/<id>/publish.json'), <dict>)"
```

Or equivalent: write `local/evaluate/runs/<id>/.publish.json.<pid>.tmp`, flush/fsync, then `os.replace` onto `publish.json`.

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
3. After validation passes, set `review_status` to **`publishing`** and atomically write `publish.json` (even on comment-only resume when grade is already `ok`). Clear `review_status` to `null` when the run is complete: durable `moodle_grade` is `ok` or `blocked`, **and** `moodle_comment` is `ok` or `skipped`. Confirmed content **mismatch** → `superseded`. Inconclusive identity → keep `publishing` (resumable).
4. **Reconcile unfinished score** (if `moodle_grade.status` is `uncertain`, `attempting`, **or** `fail` from a known pre-POST error). Order matters:
   1. Live content identity (step 5). On `mismatch` → `superseded` / stop. On `inconclusive` → keep current grade status + `publishing`, stop (retry later).
   2. `python -m nure_dl grade-status <id>` (read current Moodle grade + `needs_grading`).
   3. **Confirm success** (confirmed Moodle write only): identity **matched**, receipt status is **`uncertain`** (POST was sent; response lost — not merely `attempting` intent), saved non-null **`posted`**, Moodle grade equals that `posted` value (not merely `final_score`), and `needs_grading` is false → set `ok` (clear `baseline`), atomically write `publish.json`, continue at comment (keep `publishing` until comment completes, unless comment will be `skipped`). Do not call `-s`.
   4. **Ambiguous match (intent only):** receipt is still **`attempting`** (saved before POST; no evidence the CLI ran), live Moodle grade equals saved `posted`, and `needs_grading` is false → an instructor (or other writer) may have entered the same score in the pre-POST gap. Keep `attempting` + `publishing`, set `error` to `ambiguous grade authorship — instructor review required`, atomically write, **stop**. Do **not** claim `ok`, do **not** POST `-s`, do **not** publish the comment. Resolution: see **Ambiguous authorship** below.
   5. **Authorized retry candidate** (intended write may not have applied, or pre-POST `fail`). Identity must be **matched**. For `attempting`/`uncertain`: live Moodle grade must still equal the receipt’s original `moodle_grade.baseline` (missing/`null` baseline = was ungraded / empty). Then either:
      - **Score change still pending:** live grade does **not** equal `posted` (interrupted regrade, e.g. baseline `60`, posted `80`, Moodle still `60` even with `needs_grading: false`), or
      - **Same-score resubmission still queued:** live grade **equals** `posted` **and** `needs_grading` is true (Moodle kept the old numeric score while the verified replacement still needs grading; confirm-success cannot fire because the queue is open).
      - Action: **keep** `status` as `attempting` or `uncertain` (do **not** reset to `pending`), keep `posted` + original `baseline`, continue at step 8 for the **final** status check before any new write. A late-arriving original POST must still be recognizable there. Do **not** set `blocked`.
   6. **Pre-POST `fail` retry:** receipt status is **`fail`** and the error shows the CLI never sent `-s` (e.g. grade-page timeout / form load failure **before** POST; not an `uncertain` lost-response). Keep `publishing` and continue at step 8. If `baseline` was already captured, step 8 must recheck that the **fresh** Moodle grade still equals that saved `baseline` before any new `-s` (instructor may have changed 60→70 while we still intend to post 80). Only capture a **new** baseline when the receipt never recorded one (`baseline` still null). Do **not** treat null-baseline alone as drift.
   7. **Foreign overwrite / drifted grade** (prior write attempt only): identity matched, receipt already had a captured `baseline` or non-null `posted` from an earlier attempt, **and** live Moodle grade equals neither `baseline` nor `posted` → keep `uncertain`/`attempting`/`fail` + `publishing`, stop. Do **not** retry `-s` and do **not** treat as success. **Do not** apply this branch to a fresh `pending` receipt whose `baseline`/`posted` are still null.
   8. Otherwise keep `uncertain`/`attempting`/`fail` + `publishing` (do not complete or purge).
5. **Live content identity** (before any new `--score`, and before accepting unfinished/uncertain reconciliation):

   ```bash
   .venv/bin/python -m nure_dl submission-identity <id> --sha256 <prepare.content_sha256>
   ```

   Read **`verdict`** (not only `matched`):
   - `matched` (exit 0) — proceed.
   - `mismatch` (exit 1) — confirmed replacement: set `review_status=superseded`, atomically write `publish.json`, stop with `fail: superseded submission`.
   - `inconclusive` (exit 2) — could not find/download live file or lookup failed: leave `review_status=publishing` (or `awaiting_review` if not yet publishing), stop with `fail: identity inconclusive`. **Do not** mark superseded; resume later.
   - Missing `content_sha256` → `fail: missing content hash`. Missing local index → `fail: missing local submission`.
6. **Eligibility for a new `--score`.** If `moodle_grade.status` is already `ok`, skip to comment (step 9). If `attempting`/`uncertain`/`fail` (pre-POST), do not skip — finish step 4 first / enter step 8.
   - A `grade-status` read used only for early planning is **not** final: step 8 rechecks on the baseline capture.
   - If `needs_grading: false` and not `regrade` on that fresh check → `blocked`, clear `review_status`, stop.
   - `regrade: true` authorizes changing an existing Moodle grade; still use `baseline` + identity for interrupted-attempt recovery.
   - Transient failures before durable outcomes leave `publishing`.
7. **Retain local until comment is done.** While `proposed_comment` is non-empty and `moodle_comment` is not `ok`/`skipped`, every `-s` **must** use `--keep-local`.
8. **Grade (split from comment).** If already `ok`, skip. Otherwise:

   **Before** calling Moodle — final check (receipt may be `pending`, `attempting`, `uncertain`, or pre-POST `fail`):
   1. Run `python -m nure_dl grade-status <id>` again and treat this read as authoritative. Order matters:
      - **Confirmed write only:** if receipt status is **`uncertain`** (POST was sent) **and** live Moodle grade equals saved **`posted`** **and** `needs_grading` is false → the POST **landed**. Set `ok` (clear `baseline` / `error`), atomically write, continue at comment. Do **not** set `blocked` and do **not** POST `-s` again. `attempting` alone is only recorded intent before the CLI runs — never claim authorship from it. A fresh draft’s `final_score` alone is also not evidence.
      - Else if receipt is **`attempting`**, live grade equals saved `posted`, and `needs_grading` is false → **ambiguous authorship** (step 4.4): stop for instructor review; do not claim `ok`, block-as-foreign, or overwrite.
      - Else if this is a **first write** (`pending`, `baseline` still null): recheck eligibility on this fresh status (`needs_grading: false` and not `regrade` → `blocked`, stop). **Capture baseline now** from the live grade (numeric score string, or `null` if ungraded / empty), then proceed to 8.2. (Do this before any drift logic — an existing Moodle score on a fresh receipt is the baseline to record, not a third-value stop.)
      - Else if this is a **pre-POST `fail` retry** (or any retry that already has a saved `baseline`): recheck eligibility on this fresh status. **Require live Moodle grade to equal the saved `baseline`** before retrying `-s`. If it matches, retain that baseline and proceed to 8.2. If live equals saved `posted` and `needs_grading` is false → handle as late success / ambiguous per the branches above (not a blind overwrite). If live equals neither saved `baseline` nor `posted` → drift stop (step 4.7); do **not** post 80 over an instructor’s 70. **Never invent a new baseline** when one was already captured.
      - Else if receipt is still `attempting`/`uncertain`, live grade still equals original `baseline`, and a retry is still authorized (score change pending, or same-score with `needs_grading: true`) → proceed to step 8.2 to (re)persist intent and POST. Keep the attempt state until this decision; only the new write receipt may refresh `attempting`.
      - Else if `needs_grading: false` and `regrade` is not true → set `blocked`, clear `review_status`, atomically write, stop (do **not** POST).
      - Else if **prior write attempt** (`baseline` already captured or `posted` non-null from an earlier attempt) **and** live grade equals neither `baseline` nor `posted` → drift stop (step 4.7); do **not** overwrite. Never run this check while `baseline` and `posted` are still null on a fresh receipt.
   2. Atomically persist the intended write (**only after** the final check above chooses to send `-s`). Refresh/keep `attempting` here — never clear attempt state earlier solely to enter this step:

   ```json
   "moodle_grade": {
     "status": "attempting",
     "value": null,
     "posted": "<FINAL_SCORE>",
     "baseline": "<original pre-write Moodle grade or null>",
     "error": null
   }
   ```

   On a retry (including pre-POST `fail`), keep the **original** `baseline` already on the receipt when set (do not replace it with a drifted value).

   Then:

   ```bash
   .venv/bin/python -m nure_dl grade <id> --save <result.json> -s FINAL_SCORE --keep-local
   ```

   - Exit 0 + `moodle_grade_status: ok` → record `ok` (value from `moodle_grade`, clear `baseline`), atomically write `publish.json`, then comment. Keep `review_status=publishing` until comment is `ok`/`skipped` (or clear now only if comment will be `skipped`).
   - Exit nonzero + `moodle_grade_status: uncertain` → record `uncertain` with `posted` / `baseline` / error, keep `publishing`, **stop** (no comment, no purge). Resume at step 4.
   - Failure **before** POST (timeout loading grade page / building form, etc.) → record `fail` with `posted` + `baseline` retained, keep `publishing`, stop. Resume via step 4.6 → step 8 (do not require `pending`).
   - Other post-send failure without uncertain semantics → `fail`, keep `publishing`, stop.
   - If the process dies after saving `attempting` but before/during POST, or after Moodle accepts but before this file is updated, resume uses step 4 (`posted` vs original `baseline` vs live Moodle + `needs_grading`) — including same-score resubmissions that still need grading.
9. **Reconcile unfinished / uncertain comment** (if `moodle_comment.status` is `uncertain` **or** `attempting`, **and** `known_ids` is present — including `[]`). Write `comment.txt` if missing. Use `known_ids`, `author_userid`, and `posted` from the receipt. If `known_ids` is `null` (snapshot never succeeded), skip reconcile and go to step 10 for a fresh snapshot + attempt.

   ```bash
   .venv/bin/python -m nure_dl grade <id> \
     --comment-file local/evaluate/runs/<id>/comment.txt \
     --check-comment \
     --known-comment-ids <comma-separated known_ids> \
     --comment-author-userid <author_userid>
   ```

   Lookup matches only a **new** comment id (not in `known_ids`) from that author whose rendered Moodle HTML normalizes to the submitted plain text — not an older identical comment from a prior attempt.
   - Exit 0 + `moodle_comment_status: ok` → record `ok` with `id`, set `review_status` to `null`, atomically write `publish.json`, continue cleanup. Do **not** post again.
   - Exit 1 + `missing` → comment never landed; continue at step 10 to post (keep or reset to a new `attempting` after a fresh snapshot).
   - Exit 2 + `uncertain` → keep `uncertain`/`attempting` + `publishing`, stop (retry lookup later).
10. **Comment.** If `proposed_comment` is null/empty, set `moodle_comment.status` to `skipped`, set `review_status` to `null`, atomically write `publish.json`. If already `ok`, skip (ensure `review_status` is `null`). Otherwise write `local/evaluate/runs/<id>/comment.txt`, then:

    **a. Snapshot** (required before every new POST):

    ```bash
    .venv/bin/python -m nure_dl grade <id> --snapshot-comment
    ```

    On failure (`moodle_comment_status: fail`) → record `fail` with `known_ids: null`, keep `publishing`, stop (retry later). Do **not** POST.

    **b. Persist the intended write** before Moodle (atomic `publish.json`):

    ```json
    "moodle_comment": {
      "status": "attempting",
      "id": null,
      "posted": "<comment text>",
      "error": null,
      "known_ids": [<from snapshot>],
      "author_userid": "<from snapshot>"
    }
    ```

    **c. Post:**

    ```bash
    .venv/bin/python -m nure_dl grade <id> --comment-file local/evaluate/runs/<id>/comment.txt
    ```

    (no `-s`). Outcomes:
    - Exit 0 + `moodle_comment_status: ok` → `{ "status": "ok", "id": <moodle_comment_id>, "error": null }`, set `review_status` to `null`.
    - Exit 2 + `uncertain` → record `uncertain` with `posted`, `known_ids` (prefer CLI values; keep receipt ids if CLI omits), `author_userid`, and `error`; leave `moodle_grade` as `ok`; keep local; keep `publishing`; atomically write `publish.json`; **stop**. Resume at step 9.
    - Exit 1 + `fail` with pre-POST snapshot error inside the POST helper → **no comment was sent**. Record `fail` with `known_ids: null`; keep `publishing`; retry from step 10a. Do **not** `--check-comment` with empty/null ids.
    - Other failure → `fail` with `error`, keep grade `ok` and local, stop.
    - If the process dies after Moodle accepts the comment but before this file is updated, resume still sees `attempting` + `known_ids`/`author_userid`/`posted` and reconciles at step 9 (must not POST a duplicate).
11. Atomically write `publish.json` after each outcome change. Always keep `local/evaluate/runs/<id>/`.
12. **Cleanup after full success.** When `moodle_grade` is `ok` and `moodle_comment` is `ok` or `skipped`, purge downloads + dump if still present:

    ```bash
    .venv/bin/python -c "from nure_dl.clean import purge_local_submission; from nure_dl.settings import load_settings; purge_local_submission(load_settings().output_dir, '<id>')"
    ```

    Do **not** purge while comment is `pending`/`fail`/`uncertain`/`attempting`, grade is `uncertain`/`attempting`, or `review_status` is `awaiting_review` / `publishing`.
13. Resume: grade/comment `uncertain` or `attempting`, grade pre-POST `fail`, comment fail, `publishing` with pending score, or `identity inconclusive` → `/evaluate resume <id>`. Do not publish a `superseded` draft. Ambiguous authorship stays parked until an instructor resolves it (below) — automatic resume alone must not loop forever without that edit.

## Ambiguous authorship (instructor resolution)

When `moodle_grade.error` is `ambiguous grade authorship — instructor review required` (status still `attempting`, `review_status=publishing`), automatic `/evaluate` skips the id and `/evaluate resume` repeats the stop until `publish.json` is edited. Resolve **once** by atomically editing `publish.json`:

1. **Confirm the live score and continue feedback** (treat Moodle’s score as the intended outcome; post the prepared comment):
   - Set `moodle_grade` to `{ "status": "ok", "value": "<posted or live score>", "posted": "<same>", "baseline": null, "error": null }`.
   - Leave `moodle_comment` pending and `review_status` as `publishing` (or `null` then resume will set publishing).
   - Run `/evaluate resume <id>` → comment step only (no `-s`).
2. **Close without our feedback** (score was entered independently; do not post the prepared comment):
   - Set `moodle_grade` to `{ "status": "ok", "value": "<live Moodle score>", "posted": "<live>", "baseline": null, "error": null }`.
   - Set `moodle_comment` to `{ "status": "skipped", "id": null, "posted": null, "error": null, "known_ids": null, "author_userid": null }`.
   - Set `review_status` to `null`.
   - Write `publish.check.md` as `pass` (or `fail: closed without comment` if you want it flagged). Do **not** POST comment or `-s`. Cleanup/purge rules for a completed run apply when grade is `ok` and comment is `skipped`.

Do not clear the ambiguity by resetting to `pending` and re-POSTing `-s` while Moodle already shows the matching score — that races the instructor’s write.

## Outputs

- `local/evaluate/runs/<id>/publish.json` — Moodle accounting; `review_status` may be `awaiting_review` | `publishing` | `superseded` | `null`; grade/comment `status` may be `pending` | `attempting` | `ok` | `uncertain` | `fail` | `blocked` | `skipped`; grade may include `baseline` (pre-write Moodle score for interrupted-attempt recovery)
- Moodle assignment grade (and comment when required)

## Check

`moodle_grade.status` is `ok`, and `moodle_comment.status` is `ok` or `skipped`. Write `local/evaluate/runs/<id>/publish.check.md` with first line `pass` or `fail: <why>`. Unfinished attempt → `fail: grade attempting` / `fail: comment attempting`. Ambiguous authorship → `fail: ambiguous grade authorship` (until instructor resolves). Uncertain grade → `fail: grade uncertain`. Uncertain comment → `fail: comment uncertain`. Confirmed replacement → `fail: superseded submission`. Inconclusive identity → `fail: identity inconclusive` (draft stays resumable).
