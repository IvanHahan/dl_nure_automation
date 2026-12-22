# 02_track — Keep the record current

One job: turn each new exchange or file into an updated record, and tell me the next step.

## Inputs

- Working: new email(s) under the student's label, or my note ("met today, agreed X")
- Working: student's Notion page, `local/supervise/<year>/<slug>/status.md`
- Reference: `../../_shared/systems.md`, `../../_shared/regulations.md`

Do NOT load: other students' pages or files.

## Process

1. Pull new messages in the student's threads (`label:"КвР/<year>/<level>/<Surname>" newer_than:…`). Label any new unlabeled thread from the student.
2. Attachments → download into `local/supervise/<year>/<slug>/incoming/<YYYY-MM-DD>/`. Check the official file name against `regulations.md`; if wrong, note it (don't rename silently — the student must deliver the right name).
   Then check content, not just names:
   - **Declaration actually signed?** A Word-exported PDF with an empty «(підпис)» line and no embedded image or `/ByteRange` (КЕП) is unsigned — ask again; it blocks the АД check.
   - **ПЗ PDF:** text-searchable (text extracts), page list matches МВ §5.1 order, topic matches the order (наказ), відомість is the last appendix.
   - **АД-check file:** the full PDF, title page to the last appendix (university АД recommendations; these override МВ §5.12, which says to trim).
   - **Versions needed overall:** .docx (full text, §8.6.11); full PDF for the АД check; full PDF signed with КЕП in PAdES after approval. A "без додатків" PDF isn't required by current rules; ask the EK secretary if the department still wants one.
3. Upload to the Drive folder only files that are final (ПЗ, декларація, signed PDF). Drafts stay local.
4. Draft review (when asked): read the thesis against МВ structure (§5), formatting (§6) and the assignment; write feedback to `local/.../feedback-<date>.md`; offer a reply email.
5. Update Notion: tick checklist items, set `Етап`, rewrite `Наступний крок`, add a журнал line (date, what, link to thread).
6. Report: what changed, what's overdue, the next deadline.

## Outputs

- Updated Notion page; files in `incoming/` and/or Drive; optional reply draft

## Check

- [ ] Every new thread from the student carries the label
- [ ] Notion `Етап` and `Наступний крок` match what's actually in the Drive folder
- [ ] No email sent without my approval
