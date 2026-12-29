# 04_defense — Close the loop

One job: record the outcome and leave a clean archive plus lessons for next year.

## Inputs

- Working: defence result (from me)
- Working: student's Notion page, Drive folder, `local/supervise/<year>/<slug>/`
- Reference: `../../_shared/regulations.md` (required files, reviews, repository)

## Process

1. Set Notion `Етап` = Захищено; add result + date to журнал; rewrite `Наступний крок` as the final status.
2. Confirm the Drive folder against the required-files table, both reviews included (nothing left only in `local/`). Upload late files and verify with `rclone check`.
3. Confirm the thesis is published in the repository (not just `Workflow`): open the public page, check title, author and PDF, add the link to Notion. If it was rejected, fix and resubmit.
4. Go through the Notion checklist: tick what is confirmed, ask me about the rest (hard copy, presentation, КЕП check). Don't tick by assumption.
5. Add 2–3 lines to `../../_shared/regulations.md` or `systems.md` for anything that surprised us (changed forms, new deadlines, connector quirks). No names. Changes go through a new issue and PR.

## Outputs

- Closed Notion page; updated factory notes

## Check

- [ ] Notion shows Захищено with date
- [ ] Drive folder complete, both reviews included
- [ ] Open checklist items confirmed by me or left open on purpose
- [ ] Public repository link recorded in Notion
- [ ] Lessons written back into `_shared/`
