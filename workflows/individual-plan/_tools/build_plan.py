"""Fill the department's individual plan form from one year's data file.

Usage: python build_plan.py plan.toml previous-plan.docx out.docx [--draft]

The form is any earlier plan in the department's layout; all of its content is replaced.
Without --draft the build stops while anything is unsettled. A draft gets the prefix
"ЧЕРНЕТКА" in its file name and unconfirmed items are highlighted.
"""

from __future__ import annotations

import argparse
import copy
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

import docx
from docx.enum.text import WD_COLOR_INDEX
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.run import Run
from plan import (
    SECTIONS,
    SEMESTERS,
    Item,
    Load,
    Plan,
    fmt,
    load_plan,
    problems,
    summary,
)

DONE = "Вик."
DRAFT_PREFIX = "ЧЕРНЕТКА "
LOAD_ROW_HEIGHT = "280"  # minimum, in twips: rows still grow; keeps section I on one page
MONTHS = 10


def _text(element: Any) -> str:
    return "".join(t.text or "" for t in element.iter(qn("w:t"))).replace("\xa0", " ").strip()


def _set_paragraph(p: Any, text: str, highlight: bool = False) -> None:
    runs = p.r_lst
    first = runs[0] if runs else p.add_r()
    for extra in runs[1:]:
        p.remove(extra)
    for child in list(first):
        if child.tag != qn("w:rPr"):
            first.remove(child)
    run = Run(first, None)
    run.text = text
    if highlight:
        run.font.highlight_color = WD_COLOR_INDEX.YELLOW


def _set_cell(tc: Any, value: object, highlight: bool = False) -> None:
    paragraphs = tc.p_lst
    keep = next((p for p in paragraphs if p.r_lst), paragraphs[0])
    for p in paragraphs:
        if p is not keep:
            tc.remove(p)
    first, *rest = str(value).split("\n")
    _set_paragraph(keep, first, highlight)
    last = keep
    for line in rest:
        clone = copy.deepcopy(keep)
        last.addnext(clone)
        _set_paragraph(clone, line, highlight)
        last = clone


def _set_row(tr: Any, values: list[object], highlight: bool = False) -> None:
    cells = tr.tc_lst
    if len(cells) != len(values):
        raise ValueError(f"row has {len(cells)} cells, got {len(values)} values")
    for tc, value in zip(cells, values, strict=True):
        if value is not None:
            _set_cell(tc, value, highlight)


def _find_row(table: Table, label: str, start: int = 0) -> int:
    for i, tr in enumerate(table._tbl.tr_lst):
        if i >= start and any(_text(tc).startswith(label) for tc in tr.tc_lst):
            return i
    raise ValueError(f"the form has no row {label!r}")


def _replace_rows(table: Table, start: int, end: int, count: int) -> list[Any]:
    """Make rows [start, end) `count` copies of the first one; one blank row when empty."""
    old = table._tbl.tr_lst[start:end]
    if not old:
        raise ValueError("the form has no sample row to copy")
    new = [copy.deepcopy(old[0]) for _ in range(max(count, 1))]
    if not count:
        _set_row(new[0], [""] * len(new[0].tc_lst))
    for tr in new:
        old[0].addprevious(tr)
    for tr in old:
        table._tbl.remove(tr)
    return new[:count]


def _strip_images(document: Any) -> None:
    """Drop facsimile signatures: an earlier year's signature must never carry over."""
    for tag in ("w:drawing", "w:pict", "w:object"):
        for node in list(document.element.body.iter(qn(tag))):
            node.getparent().remove(node)
    for rid, rel in list(document.part.rels.items()):
        if rel.reltype.endswith("/image"):
            del document.part.rels[rid]


def _fill_load(table: Table, plan: Plan) -> None:
    totals: list[list[float]] = []
    for semester, header, footer in (
        ("autumn", "Осінній семестр", "Усього за осінній"),
        ("spring", "Весняний семестр", "Усього за весняний"),
    ):
        rows = [r for r in plan.load if r.semester == semester]
        start = _find_row(table, header) + 1
        new = _replace_rows(table, start, _find_row(table, footer), len(rows))
        for tr, row in zip(new, rows, strict=True):
            _fill_load_row(tr, row)
        columns = [sum(c) for c in zip(*(r.hours for r in rows), strict=True)] or [0.0] * 12
        totals.append(columns)
        _fill_totals(table, footer, columns, bool(rows) and all(r.done for r in rows))
    year = [a + b for a, b in zip(*totals, strict=True)]
    _fill_totals(table, "Усього за рік", year, all(r.done for r in plan.load))


def _fill_load_row(tr: Any, row: Load) -> None:
    hours = [fmt(h) for h in row.hours]
    done = fmt(row.total) if row.done else ""
    _set_row(
        tr,
        [row.discipline, row.groups, row.students, row.control, *hours, fmt(row.total), done],
    )
    height = tr.trPr.find(qn("w:trHeight")) if tr.trPr is not None else None
    if height is not None:
        height.set(qn("w:val"), LOAD_ROW_HEIGHT)


def _fill_totals(table: Table, label: str, columns: list[float], done: bool) -> None:
    total = fmt(sum(columns))
    tr = table._tbl.tr_lst[_find_row(table, label)]
    _set_row(tr, [None, None, *map(fmt, columns), total, total if done else ""])


def _fill_items(rows: list[Any], items: list[Item]) -> None:
    today = date.today()
    for n, (tr, item) in enumerate(zip(rows, items, strict=True), 1):
        values: list[object] = [
            n,
            item.description,
            f"{item.result}, {fmt(item.hours)} г",
            f"{item.due:%d.%m.%Y}",
            DONE if item.completed(today) else "",
            f"п.{item.point}",
        ]
        _set_row(tr, values, highlight=not item.confirmed)


def _fill_semesters(table: Table, plan: Plan, section: str) -> None:
    cursor = 0
    for semester, header in (("autumn", "Осінній семестр"), ("spring", "Весняний семестр")):
        items = plan.section(section, semester)
        start = _find_row(table, header, cursor) + 1
        end = _find_row(table, "Всього", start)
        _fill_items(_replace_rows(table, start, end, len(items)), items)
        cursor = _find_row(table, "Всього", start)
        subtotal = fmt(sum(i.hours for i in items))
        _set_cell(table._tbl.tr_lst[cursor].tc_lst[2], f"Всього: {subtotal} г")
    year = table._tbl.tr_lst[_find_row(table, "За рік", cursor)]
    _set_cell(year.tc_lst[2], f"За рік: {fmt(plan.hours(section))} г")


def _fill_organisational(table: Table, plan: Plan) -> None:
    items = plan.section("organisational")
    rows = _replace_rows(table, 1, _find_row(table, "Разом"), len(items))
    _fill_items(rows, items)
    total = table._tbl.tr_lst[_find_row(table, "Разом")]
    _set_cell(total.tc_lst[2], f"Разом: {fmt(plan.hours('organisational'))} г")


def _fill_list(table: Table, first: int, rows: list[list[object]]) -> None:
    """Fill consecutive ruled rows and blank the rest."""
    lines = table._tbl.tr_lst[first:]
    if len(rows) > len(lines):
        raise ValueError(f"the form has {len(lines)} rows, {len(rows)} needed")
    for i, tr in enumerate(lines):
        if i < len(rows):
            _set_row(tr, rows[i])
        elif _text(tr):
            _set_row(tr, [""] * len(tr.tc_lst))


def _fill_paragraphs(document: Any, plan: Plan) -> None:
    head = plan.head
    rate, norm = fmt(head["rate"]), fmt(head["annual_norm"])
    base = plan.norms["minimums"][head["position"]]
    least = ", ".join(
        f"{label} – {base[name]}х{rate}={fmt(plan.minimum(name))} г"
        for label, name in (
            ("метод", "methodical"),
            ("наукова", "scientific"),
            ("орг", "organisational"),
        )
    )
    approved = head.get("approved_on")
    replacements = (
        (r"^Протокол засідання кафедри", f"Протокол засідання кафедри {head['load_source']}"),
        (
            r"^Затверджено на засіданні",
            f"Затверджено на засіданні кафедри {approved or '«___» __________ 20___ року'}",
        ),
        (r"^Протокол №", f"Протокол № {head.get('approved_protocol') or '____'}"),
        (r"мінімальні обсяги", f"({head['position']} {rate} ставки мінімальні обсяги: {least})."),
        (
            r"^Разом за",
            (
                f"Разом за {'фактом' if _all_done(plan) else 'планом'}: ({norm}х{rate}="
                f"{fmt(plan.target)}) г – {fmt(plan.teaching())} г = "
                f"{fmt(plan.target - plan.teaching())} г, "
                f"з них: навч-метод – {fmt(plan.hours('methodical'))} г, "
                f"наукова – {fmt(plan.hours('scientific'))} г, "
                f"організ. – {fmt(plan.hours('organisational'))} г."
            ),
        ),
    )
    hits = dict.fromkeys(range(len(replacements)), 0)
    years = 0
    for p in document.paragraphs:
        text = p.text.strip()
        for n, (pattern, new) in enumerate(replacements):
            if re.search(pattern, text):
                _set_paragraph(p._p, new)
                hits[n] += 1
                break
        else:
            changed = re.sub(r"\d{4}\s*/\s*\d{4}", head["year"], text)
            if changed != text or head["year"] in text:
                _set_paragraph(p._p, re.sub(r" {2,}", " ", changed))
                years += 1
    missing = [replacements[n][0] for n, count in hits.items() if not count]
    if missing or years != 5:
        raise ValueError(f"unexpected form layout: missing {missing}, {years} of 5 year headings")


def _all_done(plan: Plan) -> bool:
    return bool(plan.load) and plan.unfinished_count(date.today()) == 0


def _fill_summary(table: Table, plan: Plan) -> None:
    for tc in table._tbl.tr_lst[0].tc_lst:
        if _text(tc).startswith("Фактично"):
            _set_cell(tc, f"Фактично виконано годин за {plan.head['year']} навчальний рік")
    sections = [fmt(plan.hours(name)) for name in SECTIONS.values()]
    teaching = [fmt(plan.teaching(s)) for s in (*SEMESTERS, None)]
    actual = fmt(plan.total) if _all_done(plan) else ""
    head = plan.head
    _set_row(
        table._tbl.tr_lst[2],
        [
            head.get("months", MONTHS),
            head["position"],
            fmt(head["rate"]),
            *teaching,
            *sections,
            "",
            actual,
            fmt(plan.target),
            "",
        ],
    )


def fill_form(plan: Plan, form: Path) -> Any:
    """Return the form with every section replaced by the plan's data."""
    document = docx.Document(str(form))
    tables = document.tables
    if len(tables) != 9:
        raise ValueError(f"unexpected form layout: {len(tables)} tables instead of 9")
    _strip_images(document)
    head = plan.head
    first, second = head["year"].split("/")
    cover: list[object] = [
        f"на {first} /{second}",
        head["position"].lower(),
        head.get("degree", ""),
        head.get("academic_title", ""),
        fmt(head["rate"]),
    ]
    _set_row(tables[0]._tbl.tr_lst[1], cover)
    _fill_load(tables[1], plan)
    _fill_paragraphs(document, plan)
    _fill_semesters(tables[2], plan, "methodical")
    _fill_semesters(tables[3], plan, "scientific")
    _fill_organisational(tables[4], plan)
    _fill_list(tables[5], 0, [[n, duty] for n, duty in enumerate(plan.duties, 1)])
    _fill_list(tables[6], 1, [[c["when"], c["text"], c["protocol"]] for c in plan.changes])
    today = date.today()
    conclusions = [
        [
            f"{first}-{second} н.р. {SEMESTERS.index(c['semester']) + 1} семестр",
            c["text"],
            c["protocol"],
        ]
        for c in plan.conclusions
        if c["semester"] in SEMESTERS and plan.unfinished_count(today, c["semester"]) == 0
    ]
    _fill_list(tables[7], 1, conclusions)
    _fill_summary(tables[8], plan)
    return document


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("data", type=Path)
    parser.add_argument("form", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--draft", action="store_true", help="build despite unsettled items")
    args = parser.parse_args()

    try:
        plan = load_plan(args.data)
    except ValueError as exc:
        print(f"Invalid plan: {exc}", file=sys.stderr)
        return 1
    print(summary(plan))
    found = problems(plan)
    for line in found:
        print(f"  - {line}")
    if found and not args.draft:
        print(f"\nNot built: {len(found)} to settle (use --draft for a marked draft).")
        return 1
    out: Path = args.out
    if args.draft and not out.name.startswith(DRAFT_PREFIX):
        out = out.with_name(DRAFT_PREFIX + out.name)
    if out.exists():
        print(f"\nNot built: {out.name} already exists. Check it for edits, then move it away.")
        return 1
    fill_form(plan, args.form).save(str(out))
    print(f"\nBuilt {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
