# 01_collect — Settle the year and gather the sources

One job: know which year is wanted and have its approved documents.

## Inputs

- Working: the department's request (NURE Gmail or Drive share notice)
- Reference: `../../_shared/sources.md` (department archive by folder), `../../../supervise/_shared/systems.md` (accounts, rclone), `../../_shared/norms.toml`, `../../_templates/`

## Process

1. **Year first.** Find who asked and for which academic year. A share notice or someone else's example does not settle it: if no message names the year, ask me and draft a question to the department. Record the answer in `year_source`.
2. Download into `local/individual-plan/src/`:
   - the **latest** approved load sheet for that year (several versions exist; use the one with the newest protocol)
   - my last plan from АПОТ-15, the checked copy if there is one, used as the blank form
   - any newer decisions on minimums or norms; update `norms.toml` with their number and date
3. Copy `_templates/plan.toml` and `_templates/activity-log.md` to `local/individual-plan/<year>/`.
4. Fill `[plan]` and every `[[load]]` row from the sheet, unchanged. `load_total` is the sheet's own total. Position and rate come from the sheet, not from last year.
5. Get the annual norm for a full position (it changes between years: 1578 in 2024/25, 1590 in the head's 2025/26 plan) and record where it came from in `norm_source`.

## Outputs

- `local/individual-plan/<year>/plan.toml` with head and load filled, `log.md` started

## Check

- `plan.py` reports no load mismatch and no empty `*_source`. If the department has not answered yet, leave the source empty and say so.
