# Supervise — ICM pipeline

Run thesis (КвР) supervision for my students: onboard → track → pre-defence package → defence.
Proven end to end on one master's defence (December 2026). Bachelor theses haven't been run yet: check their guidelines before relying on the master's rules here.

## Where things live

| Path / system | What it holds |
|---|---|
| `stages/` | pipeline in order (`01_onboard` → `02_track` → `03_package` → `04_defense`) |
| `_shared/systems.md` | accounts, connector limits, rclone recipes (read before any Drive / Gmail / Notion call) |
| `_tools/` | `docx2pdf.py` — render my .docx drafts to PDF locally |
| `../../local/supervise/ids.md` | concrete folder / file / database IDs and contacts (gitignored — this repo is public) |
| `_shared/regulations.md` | NURE/АПОТ rules: 10-step deadline chain, required files, naming |
| `_templates/` | email texts, Notion student page, local status file |
| `../../local/supervise/<year>/<slug>/` | product: thesis copies, my drafts (відгук, висновок), `status.md` (gitignored) |
| Google Drive (NURE) | official per-student folder — source of truth for submitted files |
| ElAr KhNURE (openarchive.nure.ua) | public university repository — the КЕП-signed thesis is submitted here before the defence |
| Gmail (NURE) | all student correspondence, label `КвР/<year>/<level>/<Surname>` |
| Notion (personal) | tracker: hub page + `Студенти КвР` database + one page per student |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| new student / new year folder appears | [01_onboard](stages/01_onboard/CONTEXT.md) | stage check |
| student sent files, asked something, or "what's next for X" | [02_track](stages/02_track/CONTEXT.md) | stage check |
| defence date ≤ 6 working days away | [03_package](stages/03_package/CONTEXT.md) | stage check |
| package complete, defence day / after | [04_defense](stages/04_defense/CONTEXT.md) | stage check |
| asked for status | Notion `Студенти КвР` + `local/supervise/*/*/status.md` | report, don't act |

## The rules

- Nothing outward-facing without approval: emails to students/staff are drafted, shown, then sent only after "send".
- Deadlines are **working days** before the defence. Recount from the actual defence date every time; never put a deadline on a weekend.
- Students cannot see the Drive folders. They email files to me; I upload.
- Never forward one student's documents (відгук, рецензія, висновок) to another student.
