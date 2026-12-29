# Regulations — what the university requires

Sources (in the masters Drive folder): `2026_МВ_магистр_СКС-2026.docx` (МВ, §8.1, §8.2, §8.6.11, appendices) and `+03_11_Рекомендації_перевірки АД_КвР.pdf`. Re-read them each year — numbers and forms change.

## Deadline chain (working days before defence, МВ §8.1)

| −days | Step | Who |
|---|---|---|
| 6 | Нормоконтроль + supervisor check; declaration АД present | me |
| 5 | Automated АД check (searchable PDF) → similarity report | department АД person |
| 4 | Експертний висновок про АД (Додаток К) | me |
| 4 | Відгук керівника (Додаток Д, §8.2) + my signature in відомість | me |
| 3 | Допуск (head of department) | зав. кафедри |
| 3 | Student signs КЕП (PAdES); I verify at czo.gov.ua/verify | student / me |
| 3 | Signed PDF submitted to the university repository ElAr KhNURE (see below) | person the department designates; me in 2026 |
| 2 | Two рецензії (Додаток Е); reviewer names come from the EK secretary | reviewers |
| 1 | Full package to EK | EK secretary |

Weekends and holidays don't count. Example: defence Tue 29.12 → −1 = Mon 28.12, −2 = Fri 25.12, −3 = Thu 24.12, −4 = Wed 23.12, −5 = Tue 22.12, −6 = Mon 21.12.

## Files in the student's Drive folder (МВ §8.6.11)

| File | Name | From |
|---|---|---|
| ПЗ, Word | `<year>_М_АПОТ_<group>_<Surname>_<I>_<I>.docx` | student |
| ПЗ signed КЕП (PAdES) | `<year>_М_АПОТ_<group>_<Surname>_<I>_<I>.pdf` | student |
| Авторська декларація АД (Додаток Ж) | `Декларація_<Surname>_<group>.pdf` | student |
| Повний звіт подібності | `Звіт подібності_<Surname>_<group>.pdf` | АД person |
| Експертний висновок (Додаток К) | `Експертний висновок_<Surname>_<group>.pdf` | me |
| Повідомлення про порушення АД (if any) | `Повідомлення АД_<Surname>_<group>.pdf` | me |
| Відгук керівника (Додаток Д) | `Відгук_<Surname>_<group>.pdf` | me |
| Рецензія ×2 | `Рецензія1_<Surname>_<group>.pdf`, `Рецензія2_…` | reviewers |

Rule from МВ: thesis files `Рік_Ступінь_Кафедра_Група_Автор`; others `<document>_<surname>_<group>.pdf` (the document-name prefixes above are my convention).

Also needed, not in the folder: presentation (≤15 min, §8.4), завдання (Додаток Б) and відомість (Додаток Г) inside the ПЗ, hard copy to EK secretary, dean's certificate + характеристика (dean's office), enterprise permission if applicable, optional articles / акт впровадження.

## Reviews

- **A master's thesis needs two reviews** (МВ §8.3, §8.6.9, §8.6.11). The university recommendations say «рецензія» in the singular; that doesn't reduce the number.
- A facsimile signature is enough (§8.6.1); КЕП is fine too.
- Check on arrival: student, group, topic, page and slide counts, reviewer's degree and post, signature, date.
- If either review is missing at −2, remind the student the same day. A review that arrives late still goes into the folder; ask whether the EK secretary needs a copy.

## University repository (ElAr KhNURE)

Besides the Drive folder, the КЕП-signed ПЗ must go to https://openarchive.nure.ua (МВ §8.6.8; university АД recommendations §2.2; library instruction `Instr_KvR_<year>.pdf`).

- **Deadline:** submit no later than 3 days before the defence. An administrator reviews each submission before it is published, so allow time for that (the first submission was published within a day).
- **Upload only the ПЗ PDF (PAdES).** The similarity report, expert opinion and any violation notice are not public.
- **Published = open to everyone, and only the administrator can change it.** Settle every correction before the student signs with КЕП.
- **License:** submitting accepts the «Авторський договір» on the author's behalf. The declaration must contain the permission for ХНУРЕ to store and publish the work; also get the student's written OK for me to submit it for them.
- Form fields: `_templates/repository-metadata.md`. Upload steps: `_shared/systems.md` → Repository.

## What I write

- **Відгук** (§8.2): characterise the student's work; must state the АД check passed with no violations; end with: independence, fit to the programme, admission to EK, award of «магістр з комп'ютерної інженерії, спеціалізовані комп'ютерні системи». **No grade.**
- **Format & signing of my documents:** the folder takes PDFs only (§8.6.11: 7–8 PDFs + the ПЗ .docx). My висновок and відгук need my handwritten-style signature (facsimile, §8.6.1) — no КЕП. КЕП is required only from the student (ПЗ in PAdES after admission; declaration on paper or with КЕП). Flow: generate .docx → render PDF locally (`_tools/docx2pdf.py`, TNR 14, official margins) → I sign the PDF in Preview → upload via rclone. Don't upload .docx drafts to Drive.
- **Експертний висновок** (Додаток К): based on the similarity report. Positive wording: «У тексті пояснювальної записки КвР відсутні ознаки порушення академічної доброчесності, зокрема, академічний плагіат, самоплагіат, фабрикація чи фальсифікація даних».
- Examples: my past ones on NURE Drive (`Експертн_висновок_*`, `Відгук_*`; one editable `.docx` висновок — path in `local/supervise/ids.md`), plus colleagues' current-year files in sibling student folders (read for format only).

## Student FAQ (answers with МВ references)

- **Is «Відомість кваліфікаційної роботи» a separate file?** No. It is the last appendix of the ПЗ, one page, after the graphics appendix (§5.1 table; form in Додаток Г; signing order in §5.12: student, then supervisor, then the АД checker with the % originality, then normocontrol). It is mandatory and it is not one of the §8.6.11 upload files.
- **Which thesis versions are needed, and what's in each?** (1) .docx with the full text (МВ §8.6.11). (2) PDF for the АД check: the **full** text, title page to the last appendix, searchable, named `Рік_М_АПОТ_Група_Прізвище_І_Б.pdf`. (3) PDF signed with КЕП in PAdES after approval: also full. Source: the university «Рекомендації перевірки АД КвР» (Nov 2026). Note: МВ §5.12 says to send the АД check without title pages/references/appendices; the university document is newer and wins.

## AI use (розпорядження №114Р від 22.12.2026)

- The AI-detection tool in StrikePlagiarism is **optional**; the graduating department decides when to use it (p. 5).
- The expert compares the thesis with the assignment, the declaration and **the author's statement on AI use** (p. 2).
- If fragments suggest the author's AI statement is missing or insufficient, the expert lists them in the expert opinion and sends the thesis for a re-check with the tool (p. 3).
- The AI indicator is **auxiliary only**; it can't be the sole basis for a negative decision (p. 4).

So every declaration should carry a concrete AI-use paragraph. Model text (from a colleague; the student must adapt it to what they actually did, never copy blindly):

> В процесі підготовки кваліфікаційної роботи як допоміжний інструмент використовувалася генеративна мовна модель [назва, версія]. Її застосовано з метою пошуку та попередньої систематизації [чого саме]. Отриману інформацію автором перевірено за першоджерелами, критично проаналізовано і враховано при самостійному проєктуванні [методу, програмного коду, моделі тощо]. Також генеративна мовна модель використовувалась для редагування стилістики, орфографії та оформлення тексту пояснювальної записки.

Ask for this paragraph in the kickoff email, before the declaration is signed, so it isn't re-signed later.
