# Individual plan — ICM pipeline

Fill in my yearly individual plan (індивідуальний план роботи викладача): collect → confirm → build → deliver.
One plan covers one academic year: the autumn semester plus the following spring.

## Where things live

| Path / system | What it holds |
|---|---|
| `stages/` | pipeline in order (`01_collect` → `02_confirm` → `03_build` → `04_deliver`) |
| `_shared/norms.toml` | time norms and category minimums, read by the tools |
| `_shared/sources.md` | the department's Drive archive: plans by year, protocols, loads, reports |
| `../../local/individual-plan/ids.md` | concrete Drive and Notion IDs (gitignored) |
| Notion (personal) | `Індивідуальний план` page: links and yearly status |
| `_templates/` | `plan.toml` (one year's data), `activity-log.md` (running log) |
| `_tools/` | `plan.py` checks the data, `build_plan.py` fills the form, `docx2pdf.py` renders the PDF |
| `../supervise/_shared/systems.md` | accounts, connector limits, rclone recipes |
| `../../local/individual-plan/<year>/` | product: `plan.toml`, `log.md`, built plans (gitignored — this repo is public) |
| `../../local/individual-plan/src/` | downloaded load sheets, norms, earlier plans (gitignored) |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| I published, taught or organised something | add a line to `log.md` | — |
| a new load sheet arrives, or a plan is requested | [01_collect](stages/01_collect/CONTEXT.md) | stage check |
| the year's sources are in place | [02_confirm](stages/02_confirm/CONTEXT.md) | stage check |
| every item is confirmed | [03_build](stages/03_build/CONTEXT.md) | stage check |
| I approved the built plan | [04_deliver](stages/04_deliver/CONTEXT.md) | stage check |
| asked "do we have enough hours?" | run `plan.py` | report, don't edit |

## The rules

- **Never invent work or hours.** A shortfall is reported to me; I decide what real work fills it.
- Hours are never typed in: each is quantity × rate ÷ co-authors, checked against `norms.toml`.
- An item counts only with evidence: `record: <document>` or `confirmed: <date>` (I said so). Last year's plan is not evidence.
- "Вик." and the conclusions go only on finished work.
- Signatures are mine and the head's. The tools strip old facsimiles and never add new ones.
- Nothing leaves this machine (Drive, email) without my approval of that exact file.
