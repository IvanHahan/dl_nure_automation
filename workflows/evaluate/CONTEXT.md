# Evaluate — the pipeline

Prepare a scoped work list, write an editable per-submission verdict, then publish score and comment to Moodle with separate outcomes.

| Stage | Job |
|---|---|
| `01_prepare` | Scope queue, dump, rubric link |
| `02_judge` | Editable verdict + proposed score/comment |
| `03_publish` | Moodle write; record grade vs comment |

Each stage's `CONTEXT.md` holds inputs, process, outputs, and check.

Factory (stable): `_shared/`, `guidelines/`, `src/nure_dl/`  
Product (per run): `local/evaluate/batches/`, `local/evaluate/runs/`

Status is whatever exists on disk under `local/evaluate/`.
