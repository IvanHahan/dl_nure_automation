# Individual plan — the pipeline

| Stage | Job |
|---|---|
| `01_collect` | Settle the year; get the approved load, norms and last plan; start `plan.toml` |
| `02_confirm` | Turn the log and records into items; get my answer on every one |
| `03_build` | Check hours, build the .docx and PDF, inspect the pages |
| `04_deliver` | My review, upload, verification |

Each stage's `CONTEXT.md` holds inputs, process, outputs, and check.

Factory (stable): `_shared/`, `_templates/`, `_tools/`
Product (per year): `local/individual-plan/<year>/`

Status = the output of `plan.py` on that year's `plan.toml`.

A plan is built twice: at the start of the year as a plan (`done = false`), and after each semester with finished work marked.
