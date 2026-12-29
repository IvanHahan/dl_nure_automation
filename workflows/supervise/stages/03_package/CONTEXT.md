# 03_package — Walk the deadline chain to the defence

One job: get every file in `regulations.md` into the student's Drive folder by its working-day deadline, writing my two documents on the way.

## Inputs

- Working: final ПЗ PDF + декларація (from 02_track), similarity report (from the department АД person)
- Working: student's Notion page
- Reference: `../../_shared/regulations.md` (deadline chain, required files, what I write)
- Reference: `../../_templates/` — `vidguk.md`, `vysnovok.md`, `email-next-steps.md`, `repository-metadata.md`; renderer `../../_tools/docx2pdf.py`

## Process

All Drive transfers go through rclone (`../../_shared/systems.md` → rclone). Only PDFs go into the folder, plus the ПЗ .docx (§8.6.11); drafts stay local.

1. Recompute the chain from the defence date (working days) and compare with the Notion checklist; fix dates.
2. **−6/−5:** check ПЗ against the assignment and МВ; confirm the declaration (with the AI paragraph, 114Р); send the **full** PDF for the АД check. Upload the ПЗ .docx, declaration and full similarity report once final.
3. **−4:** from the similarity report + declaration, generate the висновок (Додаток К) and відгук (Додаток Д) as .docx (`_templates/vysnovok.md`, `vidguk.md`), render PDFs locally with `../../_tools/docx2pdf.py`, show me. I sign the PDFs with a facsimile (no КЕП needed, §8.6.1). Upload the signed PDFs; verify with `rclone check`.
4. **−4:** email the student (reply in their thread): висновок attached + what's next — see `_templates/email-next-steps.md`. The висновок's "дата і спосіб надання" must match the send date.
5. **−4 → −3, допуск (§8.6.7):** student sends the final PDF (matches the .docx) with their facsimile on the title page and відомість + the presentation. I add my facsimile and send ПЗ + презентація + відгук to the head of department. The head adds a facsimile and returns the file to the student and the EK secretary.
   Before КЕП, check the title page and task form once more: current faculty name, submission date and all calendar-plan dates filled in. After КЕП, any fix means new signatures.
6. **−3:** student signs that file with КЕП in PAdES — **last**, because any later edit breaks the signature. Check `/ByteRange` + `/SubFilter ETSI.CAdES.detached`, matching page count; I verify at czo.gov.ua/verify. Upload as `<year>_М_АПОТ_<group>_<Surname>_<I>_<I>.pdf`.
7. **−3:** submit the signed PDF to the university repository (`regulations.md` → University repository; `systems.md` → Repository). Fill `repository-metadata.md` into `local/.../outputs/repository/`, create the draft, verify it, show me. Accept the license and submit only after my "yes". Log the submission number and status in Notion.
8. **−2:** student gets the reviewers' names from the EK secretary (§8.6.9) and sends both рецензії; check them (`regulations.md` → Reviews) and upload as `Рецензія1/2_<Surname>_<group>.pdf`. If one is missing by the end of the day, draft a reminder. Hard copy of the ПЗ goes to the EK secretary (§8.6.10).
9. **−1:** `rclone lsjson` the folder against the required-files table; check the repository status; report gaps to me.

## Outputs

- My signed висновок + відгук in the folder; complete folder by −1
- Thesis submitted to the repository

## Check

- [ ] Висновок states the АД result explicitly; відгук has all §8.2 closing points and no grade
- [ ] Every required file present with the official name (`rclone check` clean), no .docx drafts left in Drive
- [ ] Both reviews in the folder, checked and signed
- [ ] Repository submission made; number and status in Notion
- [ ] Notion `Етап` = Рецензії (or later), checklist complete except defence
