# 02_confirm — Settle every item

One job: a list of work that I really did (or really plan), each item with evidence.

## Inputs

- Working: `local/individual-plan/<year>/plan.toml`, `log.md`
- Reference: `../../_shared/norms.toml`, `../../_shared/sources.md`

## Process

1. Turn log lines and found records into `[[item]]` entries. Add `evidence = "record: …"` only when the document was opened and it shows this work, this year and my name.
2. Look for more records: the department archive (`sources.md`: protocols, programmes, reports), publications (profiles, sent mail), Moodle courses, supervised theses.
3. Everything without a record goes into **one** message of short yes/no questions, with the hours at stake. Cover:
   - **Teaching:** did I teach every row of the load?
   - **Courses:** new or revised programmes, new labs, Moodle materials. Which courses were new to me?
   - **Theses:** how many assignments, нормоконтроль, plagiarism checks
   - **Publications:** title, year, category or quartile, number of co-authors, chapter size
   - **Duties:** curatorship (group, year of study), committees, career guidance, courses and certificates
4. Write my answers in as `evidence = "confirmed: YYYY-MM-DD"`. Delete what I deny. A guess stays unconfirmed.
5. Set `done = true` only for finished work. For a year still running, planned items stay `done = false`.
6. Run `python _tools/plan.py plan.toml`. If hours are short, show me the gap and which **kinds** of work the norms allow. Do not raise rates to close it.

## Outputs

- `plan.toml` where every item has evidence

## Check

- No `unconfirmed` lines from `plan.py`. A remaining shortfall is mine to resolve.
