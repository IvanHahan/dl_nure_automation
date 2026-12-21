"""Tests for lab activity section matching, numbering, and assignment apply."""

from __future__ import annotations

import unittest

from bs4 import BeautifulSoup

from nure_dl.activities import (
    LabActivities,
    _lab_number_for_plan,
    _lab_section_targets,
    _section_group_score,
    apply_activities,
)
from nure_dl.schedule import ParsedSchedule, ScheduledLab, ScheduleEntry


def _schedule(*entries: ScheduleEntry) -> ParsedSchedule:
    return ParsedSchedule(
        teacher="Teacher",
        source="test",
        subjects={"ТПКС": "Технології проєктування комп'ютерних систем"},
        entries=list(entries),
    )


def _entry(day: str, group: str) -> ScheduleEntry:
    return ScheduleEntry(
        date=day,
        weekday="Понеділок",
        week=1,
        pair=1,
        time="08:00 09:35",
        subject="ТПКС",
        kind="Лб",
        mode="DL",
        groups=[group],
        raw=f"ТПКС Лб DL {group}",
    )


def _lab(day: str, group: str) -> ScheduledLab:
    return ScheduledLab(
        subject="ТПКС",
        groups=(group,),
        mode="DL",
        date=day,
        first_pair=1,
        last_pair=2,
        starts_at="08:00",
        ends_at="09:35",
    )


def _attendance_html(rows: list[tuple[str, str, str, str]]) -> BeautifulSoup:
    body = []
    for day, hours, audience, description in rows:
        body.append(
            "<tr>"
            "<td class='cell'>0</td>"
            f"<td class='cell'>{day}</td>"
            f"<td class='cell'>{hours}</td>"
            f"<td class='cell'>{audience}</td>"
            f"<td class='cell'>{description}</td>"
            "</tr>"
        )
    html = "<table class='generaltable'><tbody>" + "".join(body) + "</tbody></table>"
    return BeautifulSoup(html, "lxml")


class SectionMatchTests(unittest.TestCase):
    def test_shared_numeric_ending_is_not_a_match(self) -> None:
        self.assertEqual(_section_group_score("ПЗПІ-24-2", "КІУКІ-24-2"), 0)

    def test_exact_and_normalized_labels_match(self) -> None:
        self.assertEqual(_section_group_score("КІУКІ-24-2", "КІУКІ-24-2"), 3)
        self.assertEqual(_section_group_score("КІУКИ-24-2", "КІУКІ-24-2"), 2)

    def test_multi_group_heading_matches_listed_group(self) -> None:
        self.assertEqual(
            _section_group_score("КІУКІ-24-1, КІУКІ-24-2", "КІУКІ-24-2"),
            3,
        )

    def test_missing_group_section_is_not_replaced_by_another_group(self) -> None:
        courses = {
            1: (
                "ТПКС",
                [
                    {
                        "number": 3,
                        "title": "Лабораторні роботи: ПЗПІ-24-2",
                        "modules": [],
                    }
                ],
            )
        }
        targets = _lab_section_targets(
            courses,
            "ТПКС",
            "КІУКІ-24-2",
            {"ТПКС": "Технології проєктування комп'ютерних систем"},
        )
        self.assertEqual(targets, [])


class LabNumberTests(unittest.TestCase):
    def test_next_number_follows_group_attendance_not_posted_assignments(self) -> None:
        soup = _attendance_html(
            [
                (
                    "Mon 07 Dec 2026",
                    "8:00AM - 9:35AM",
                    "Group: КІУКІ-24-2",
                    "Лабораторна робота 1",
                )
            ]
        )
        schedule = _schedule(
            _entry("2026-12-07", "КІУКІ-24-2"),
            _entry("2026-12-14", "КІУКІ-24-2"),
        )
        number = _lab_number_for_plan(
            soup, schedule, _lab("2026-12-14", "КІУКІ-24-2"), "КІУКІ-24-2"
        )
        self.assertEqual(number, 2)

    def test_falls_back_to_schedule_count_when_group_has_no_attendance(self) -> None:
        soup = _attendance_html([])
        schedule = _schedule(
            _entry("2026-12-07", "КІУКІ-24-2"),
            _entry("2026-12-14", "КІУКІ-24-2"),
        )
        number = _lab_number_for_plan(
            soup, schedule, _lab("2026-12-14", "КІУКІ-24-2"), "КІУКІ-24-2"
        )
        self.assertEqual(number, 2)


class _FakeClient:
    def __init__(self) -> None:
        self.base_url = "https://dl.example"
        self.created: list[str] = []
        self.sections = [
            {
                "number": 4,
                "title": "Лабораторні роботи",
                "modules": [],
            }
        ]

    def get_text(self, path: str) -> str:
        return path

    def get_course_sections(self, course_id: int, html: str) -> list[dict]:
        return self.sections

    def post_form(self, path: str, data: dict, referer: str) -> None:
        name = str(data["name"])
        self.created.append(name)
        self.sections[0]["modules"].append({"module": "assign", "name": name})


class ApplyActivitiesTests(unittest.TestCase):
    def test_shared_section_creates_assignment_once(self) -> None:
        lab = _lab("2026-12-14", "КІУКІ-24-1")
        plan = [
            LabActivities(
                lab,
                "КІУКІ-24-1",
                "Лабораторна робота 2",
                11,
                4,
                "99",
                False,
                True,
            ),
            LabActivities(
                lab,
                "КІУКІ-24-2",
                "Лабораторна робота 2",
                11,
                4,
                "99",
                False,
                True,
            ),
        ]
        client = _FakeClient()

        def fake_load_form(client, path, marker):
            return None, {}

        from nure_dl import activities

        original = activities._load_form
        activities._load_form = fake_load_form
        try:
            apply_activities(client, plan)
        finally:
            activities._load_form = original
        self.assertEqual(client.created, ["Лабораторна робота 2"])


if __name__ == "__main__":
    unittest.main()
