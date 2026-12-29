# 03_build — Build and inspect

One job: a .docx and a PDF that match the data and look right.

## Inputs

- Working: `plan.toml`, last plan's .docx as the form
- Reference: `../../_tools/`

## Process

Run from the repo root with `.venv/bin/python`, `T=workflows/individual-plan/_tools`:

1. `python $T/build_plan.py plan.toml form.docx "<out>.docx"`. It stops while anything is unsettled. `--draft` builds anyway: the file name gets `ЧЕРНЕТКА` and unconfirmed rows are highlighted.
   File name: `<ПРІЗВИЩЕ> <І.П.> (<rate> <position>) Індивідуальний план роботи викладача <year>.docx`.
2. `python $T/docx2pdf.py "<out>.docx" "<out>.pdf" <empty work dir>`. It fails if any text differs. Needs Google Chrome; do not use Pages, it changes the layout.
3. Render **every** PDF page to an image and look at it: vertical headers inside their cells, no wrapped numbers, section I on one page, no page holding only a page number.

Already in the department's form, so leave them: typed page numbers ("3" and "4" on one page), the yellow minimums line, no bottom border under section III.

## Outputs

- `.docx` and `.pdf` in `local/individual-plan/<year>/`

## Check

- Built without `--draft`; every page inspected
