"""Tests for the individual plan workflow tools. All data is made up."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from datetime import date
from pathlib import Path

import docx

WORKFLOW = Path(__file__).resolve().parent.parent / "workflows" / "individual-plan"
sys.path.insert(0, str(WORKFLOW / "_tools"))

import build_plan
from plan import Item, Part, Plan, load_plan, problems

TEMPLATE = WORKFLOW / "_templates" / "plan.toml"
TODAY = date(2001, 7, 1)


def item(norm: str, units: float, rate: float, **kwargs: object) -> Item:
    authors = kwargs.pop("authors", 1)
    base = Item(
        semester="autumn",
        text=f"Робота {norm}",
        result="Протокол",
        due=date(2001, 1, 31),
        evidence="confirmed: 2001-06-01",
        done=False,
        parts=(Part(norm, units, rate, authors),),
    )
    return replace(base, **kwargs)


def ready_plan() -> Plan:
    """750 hours: 230 teaching, 450 methodical, 30 scientific, 40 organisational."""
    plan = load_plan(TEMPLATE)
    plan.items = [
        item("3.10.existing", 6, 75),
        item("4.5", 1, 30, semester="spring"),
        item("5.59", 1, 40, semester="spring"),
    ]
    return plan


def blank_form() -> docx.document.Document:
    """The department form's skeleton, filled with another year's values."""
    form = docx.Document()
    for text in (
        "І. Навчальна робота на 1999/2000 навчальний рік",
        "Протокол засідання кафедри №9 від 09.09.1999",
        "Затверджено на засіданні кафедри",
        "Протокол № 99",
        "(Асистент мінімальні обсяги: старі)",
        "Разом за фактом: старе",
        "ІІ. Методична робота 1999/2000 навчальний рік",
        "ІІІ. Наукова робота 1999 /2000 навчальний рік",
        "ІV. Організаційна робота 1999 /2000 навчальний рік",
        "VІІІ. Зведена таблиця на 1999/2000 навчальний рік",
    ):
        form.add_paragraph(text)

    def table(columns: int, rows: list[list[str]]) -> None:
        t = form.add_table(rows=0, cols=columns)
        for values in rows:
            cells = t.add_row().cells
            for cell, value in zip(cells, values, strict=False):
                cell.text = value

    def total_row(t: docx.table.Table, row: int) -> None:
        """Merge the first three cells, as the form's 16-cell total rows do."""
        label = t.rows[row].cells[0].text
        t.cell(row, 0).merge(t.cell(row, 2)).text = label

    old = ["СТАРЕ"] * 18
    table(5, [["Навчальний рік"], ["на 1999 /2000"]])
    table(
        18,
        [
            ["Осінній семестр"], old, old, ["Усього за осінній семестр"],
            ["Весняний семестр"], old, ["Усього за весняний семестр"], ["Усього за рік"],
        ],
    )  # fmt: skip
    for row in (3, 6, 7):
        total_row(form.tables[1], row)
    section = [
        ["", "Осінній семестр"], old[:6], old[:6], ["", "", "Всього: 1 г"],
        ["", "Весняний семестр"], old[:6], ["", "", "Всього: 1 г"], ["", "", "За рік: 2 г"],
    ]  # fmt: skip
    table(6, section)
    table(6, section)
    table(6, [["№"], old[:6], ["", "", "Разом: 1 г"], [""]])
    table(2, [old[:2], ["", ""]])
    table(3, [["Дата"], old[:3], [""]])
    table(3, [["Навчальний рік"], old[:3], old[:3]])
    table(13, [["Фактично виконано"], [""], old[:13]])
    return form


def all_text(document: docx.document.Document) -> str:
    cells = [c.text for t in document.tables for r in t.rows for c in r.cells]
    return "\n".join([p.text for p in document.paragraphs] + cells)


class HoursTests(unittest.TestCase):
    def test_hours_are_quantity_times_rate(self) -> None:
        self.assertEqual(Part("3.9.lab", 72, 0.5).hours, 36)

    def test_shared_work_is_split_and_rounded_down(self) -> None:
        part = Part("4.17", 3, 50, authors=6)
        self.assertEqual(part.hours, 24)
        self.assertIn("6 співавт.", part.formula)


class ProblemTests(unittest.TestCase):
    def assert_problem(self, plan: Plan, text: str) -> None:
        found = problems(plan, TODAY)
        self.assertTrue(any(text in f for f in found), found)

    def test_settled_plan_has_no_problems(self) -> None:
        self.assertEqual(problems(ready_plan(), TODAY), [])

    def test_shortfall_is_reported_and_not_filled(self) -> None:
        plan = ready_plan()
        plan.items[0] = item("3.10.existing", 6, 70)
        self.assert_problem(plan, "shortfall: 30 г (720 of 750)")
        self.assertEqual(plan.total, 720)

    def test_minimums_are_checked(self) -> None:
        plan = ready_plan()
        plan.items.pop()
        self.assert_problem(plan, "organisational: 0 г is below the minimum 25")

    def test_items_need_evidence(self) -> None:
        for evidence in ("", "probably", "confirmed:"):
            plan = ready_plan()
            plan.items[0] = replace(plan.items[0], evidence=evidence)
            self.assert_problem(plan, "unconfirmed: Робота 3.10.existing")

    def test_rates_are_held_to_the_norms(self) -> None:
        cases = {
            "exceeds norm 3.2.new": item("3.2.new", 1, 41),
            "looks like a balancing figure": item("3.2.new", 1, 34.5),
            "is fixed at 4": item("3.21.thesis", 1, 3),
            "is not in norms.toml": item("3.99", 1, 1),
            "allows 40 г a year": item("5.59", 2, 40),
        }
        for text, bad in cases.items():
            plan = ready_plan()
            plan.items.append(bad)
            self.assert_problem(plan, text)

    def test_done_requires_a_past_due_date(self) -> None:
        plan = ready_plan()
        plan.items[0] = replace(plan.items[0], done=True, due=date(2001, 8, 1))
        self.assert_problem(plan, "marked done before its due date")

    def test_conclusion_requires_finished_semester(self) -> None:
        plan = ready_plan()
        plan.conclusions = [{"semester": "autumn", "text": "Виконано", "protocol": "№ 1"}]
        self.assert_problem(plan, "conclusion for autumn, but 2 entries are not done")

    def test_load_must_match_the_sheet(self) -> None:
        plan = ready_plan()
        plan.head["load_total"] = 231
        self.assert_problem(plan, "load rows sum to 230, sheet says 231")

    def test_decimal_load_matches_sheet_at_reported_precision(self) -> None:
        plan = ready_plan()
        plan.load = [replace(plan.load[0], hours=(230, 0.1, 0.2, *([0] * 9)))]
        plan.head["load_total"] = 230.3
        self.assertEqual(problems(plan, TODAY), [])


class FormTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.form = self.dir / "form.docx"
        blank_form().save(str(self.form))

    def test_old_content_is_replaced(self) -> None:
        text = all_text(build_plan.fill_form(ready_plan(), self.form))
        self.assertNotIn("СТАРЕ", text)
        self.assertNotIn("1999", text)
        self.assertIn("За рік: 450 г", text)
        self.assertIn("Разом: 40 г", text)

    def test_unfinished_work_gets_no_completion_marks(self) -> None:
        text = all_text(build_plan.fill_form(ready_plan(), self.form))
        self.assertNotIn(build_plan.DONE, text)
        self.assertIn("Разом за планом", text)

    def test_only_finished_items_are_marked(self) -> None:
        plan = ready_plan()
        plan.items[0] = replace(plan.items[0], done=True)
        text = all_text(build_plan.fill_form(plan, self.form))
        self.assertEqual(text.count(build_plan.DONE), 1)

    def test_unconfirmed_work_prevents_completion_marks_and_conclusion(self) -> None:
        plan = ready_plan()
        plan.load = [replace(row, done=True) for row in plan.load]
        plan.items = [replace(entry, done=True) for entry in plan.items]
        plan.items[0] = replace(plan.items[0], evidence="")
        plan.conclusions = [{"semester": "autumn", "text": "Виконано", "protocol": "№ 1"}]
        document = build_plan.fill_form(plan, self.form)
        self.assertEqual(document.tables[2].cell(1, 4).text, "")
        text = all_text(document)
        self.assertIn("Разом за планом", text)
        self.assertNotIn("Виконано", text)

    def test_empty_parts_are_reported_by_both_commands(self) -> None:
        data = self.dir / "empty-parts.toml"
        item_start = TEMPLATE.read_text(encoding="utf-8").split("parts = [", 1)[0]
        data.write_text(f"{item_start}parts = []\n", encoding="utf-8")
        tools = WORKFLOW / "_tools"
        output = self.dir / "out.docx"
        for args in (
            [tools / "plan.py", data],
            [tools / "build_plan.py", data, self.form, output, "--draft"],
        ):
            with self.subTest(script=args[0]):
                result = subprocess.run(
                    [sys.executable, *args], check=False, capture_output=True, text=True
                )
                self.assertEqual(result.returncode, 1)
                self.assertIn("item needs at least one part", result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_unsettled_plan_is_not_built_unless_draft(self) -> None:
        out = self.dir / "out.docx"
        script = str(WORKFLOW / "_tools" / "build_plan.py")
        command = [sys.executable, script, str(TEMPLATE), str(self.form), str(out)]
        self.assertEqual(subprocess.run(command, check=False, capture_output=True).returncode, 1)
        self.assertFalse(out.exists())
        draft = [*command, "--draft"]
        self.assertEqual(subprocess.run(draft, check=False, capture_output=True).returncode, 0)
        self.assertTrue((self.dir / "ЧЕРНЕТКА out.docx").exists())
        self.assertEqual(subprocess.run(draft, check=False, capture_output=True).returncode, 1)


if __name__ == "__main__":
    unittest.main()
