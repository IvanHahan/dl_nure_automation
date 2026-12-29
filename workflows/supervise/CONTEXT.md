# Supervise — the pipeline

| Stage | Job |
|---|---|
| `01_onboard` | Find the student's Drive folder, schedule slot, email; create Gmail label + Notion page; send the kickoff email |
| `02_track` | Log every exchange, file incoming documents, update Notion stage / next step |
| `03_package` | Walk the 10-step chain to the defence; draft my висновок + відгук; assemble the folder; submit the signed thesis to the repository |
| `04_defense` | Confirm package and repository publication, record result, archive |

Each stage's `CONTEXT.md` holds inputs, process, outputs, and check.

Factory (stable): `_shared/`, `_templates/`
Product (per student): Drive folder, Gmail label, Notion page, `local/supervise/<year>/<slug>/`

Status = the student's Notion page (`Етап`, checklist) cross-checked against what is actually in the Drive folder.
