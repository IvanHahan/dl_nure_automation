"""Prepare and create Moodle activities for labs in the teacher timetable."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime

from bs4 import BeautifulSoup, Tag

from nure_dl.client import MoodleClient
from nure_dl.course import _LAB_SECTION_RE, parse_course_fullname
from nure_dl.schedule import (
    ParsedSchedule,
    ScheduledLab,
    _norm_group,
    lab_number_from_title,
    scheduled_labs,
)


@dataclass(frozen=True)
class LabActivities:
    lab: ScheduledLab
    group: str
    name: str
    course_id: int
    section_number: int
    attendance_id: str
    assignment_exists: bool
    attendance_exists: bool


def plan_activities(
    client: MoodleClient,
    course_ids: tuple[int, ...],
    schedule: ParsedSchedule,
    day: date,
) -> list[LabActivities]:
    labs = scheduled_labs(schedule, day)
    if not labs:
        return []

    courses = {}
    for course_id in course_ids:
        html = client.get_text(f"/course/view.php?id={course_id}")
        sections = client.get_course_sections(course_id, html)
        if not sections:
            raise SystemExit(
                f"Could not verify Moodle sections for course {course_id}."
            )
        courses[course_id] = (parse_course_fullname(html) or "", sections)

    plan = []
    seen_groups = set()
    attendance_pages: dict[str, BeautifulSoup] = {}
    for lab in labs:
        if lab.last_pair not in {lab.first_pair, lab.first_pair + 1}:
            raise SystemExit(
                f"Expected one slot or two consecutive slots for "
                f"{lab.subject} {', '.join(lab.groups)} "
                f"(pairs {lab.first_pair}-{lab.last_pair})."
            )
        if not lab.groups:
            raise SystemExit(
                f"Scheduled lab {lab.subject} on {lab.date} has no groups."
            )
        for group in lab.groups:
            if (lab.subject, group) in seen_groups:
                raise SystemExit(
                    "Activity creation needs one scheduled lab per group per day."
                )
            seen_groups.add((lab.subject, group))
            targets = _lab_section_targets(
                courses, lab.subject, group, schedule.subjects
            )
            if len(targets) != 1:
                raise SystemExit(
                    f"Expected one Moodle lab section for {lab.subject} {group}, "
                    f"found {len(targets)}."
                )
            course_id, section = targets[0]
            attendance = [
                module
                for course_section in courses[course_id][1]
                for module in course_section["modules"]
                if module.get("module") == "attendance"
            ]
            if len(attendance) != 1:
                raise SystemExit(
                    f"Expected one Attendance activity for course {course_id}."
                )
            attendance_id = str(attendance[0]["id"])
            soup = attendance_pages.get(attendance_id)
            if soup is None:
                soup = _attendance_manage_soup(client, attendance_id)
                attendance_pages[attendance_id] = soup
            number = _lab_number_for_plan(soup, schedule, lab, group)
            name = f"Лабораторна робота {number}"
            plan.append(
                LabActivities(
                    lab,
                    group,
                    name,
                    course_id,
                    int(section["number"]),
                    attendance_id,
                    _assignment_exists(section, name),
                    _attendance_exists(soup, attendance_id, lab, group, name),
                )
            )
    return plan


def _lab_section_targets(
    courses: dict[int, tuple[str, list[dict]]],
    subject: str,
    group: str,
    subjects: dict[str, str],
) -> list[tuple[int, dict]]:
    scored: list[tuple[int, int, dict]] = []
    for course_id, (course_name, sections) in courses.items():
        if not _matches_subject(course_name, subject, subjects):
            continue
        labeled: list[tuple[int, dict]] = []
        bare: list[dict] = []
        for section in sections:
            title = " ".join(
                (section.get("title") or section.get("name") or "").split()
            )
            match = _LAB_SECTION_RE.fullmatch(title)
            if match:
                score = _section_group_score(match[1].strip(), group)
                if score:
                    labeled.append((score, section))
            elif re.fullmatch(r"Лабораторні роботи", title, re.IGNORECASE):
                bare.append(section)
        if labeled:
            best = max(score for score, _ in labeled)
            scored.extend(
                (best, course_id, section)
                for score, section in labeled
                if score == best
            )
        elif len(bare) == 1 and not any(
            _LAB_SECTION_RE.fullmatch(
                " ".join((section.get("title") or section.get("name") or "").split())
            )
            for section in sections
        ):
            # Course-wide lab folder (e.g. ПМН) with no per-group sections.
            scored.append((1, course_id, bare[0]))
    if not scored:
        return []
    best = max(score for score, _, _ in scored)
    return [
        (course_id, section) for score, course_id, section in scored if score == best
    ]


def _section_group_score(section_group: str, group: str) -> int:
    """Rank how well a Moodle section label matches a timetable group.

    Only exact or normalized labels count. A shared ``NN-N`` ending is not
    enough, so ``КІУКІ-24-2`` does not match ``ПЗПІ-24-2``.
    """
    labels = [part.strip() for part in re.split(r"[,;]", section_group) if part.strip()]
    if not labels:
        labels = [section_group]
    best = 0
    for label in labels:
        if label.casefold() == group.casefold():
            best = max(best, 3)
        elif _norm_group(label) == _norm_group(group):
            best = max(best, 2)
    return best


def _lab_number_for_plan(
    soup: BeautifulSoup,
    schedule: ParsedSchedule,
    lab: ScheduledLab,
    group: str,
) -> int:
    existing = _attendance_lab_on_day(soup, lab, group)
    if existing is not None:
        return existing
    att_nums = _attendance_lab_numbers(soup, group)
    if att_nums:
        return max(att_nums) + 1
    return _schedule_lab_number(schedule, lab, group)


def _schedule_lab_number(
    schedule: ParsedSchedule, lab: ScheduledLab, group: str
) -> int:
    number = len(
        {
            entry.date
            for entry in schedule.entries
            if entry.kind == "Лб"
            and entry.subject == lab.subject
            and group in entry.groups
            and entry.date <= lab.date
        }
    )
    return number or 1


def _attendance_manage_soup(client: MoodleClient, attendance_id: str) -> BeautifulSoup:
    html = client.get_text(
        f"/mod/attendance/manage.php?id={attendance_id}&view=5&lang=en"
    )
    return BeautifulSoup(html, "lxml")


def _attendance_rows(soup: BeautifulSoup) -> list[tuple[str, str, str, str]]:
    table = soup.select_one("table.generaltable")
    if table is None:
        return []
    rows: list[tuple[str, str, str, str]] = []
    for row in table.select("tbody tr"):
        cells = row.select("td.cell")
        if len(cells) < 5:
            continue
        rows.append(tuple(cell.get_text(" ", strip=True) for cell in cells[1:5]))
    return rows


def _attendance_lab_on_day(
    soup: BeautifulSoup, lab: ScheduledLab, group: str
) -> int | None:
    day_label = date.fromisoformat(lab.date).strftime("%a %d %b %Y").replace(" 0", " ")
    for session_day, hours, audience, description in _attendance_rows(soup):
        if session_day.replace("Sept", "Sep").replace(" 0", " ") != day_label:
            continue
        if audience != f"Group: {group}":
            continue
        if not re.match(r"^(?:лабораторн|лр|лб)", description, re.IGNORECASE):
            continue
        try:
            window = tuple(
                datetime.strptime(
                    value.strip().replace(" ", ""),
                    "%I:%M%p" if ":" in value else "%I%p",
                ).strftime("%H:%M")
                for value in hours.split("-")
            )
        except ValueError:
            continue
        if window != (lab.starts_at, lab.ends_at):
            continue
        return lab_number_from_title(description)
    return None


def _attendance_lab_numbers(soup: BeautifulSoup, group: str) -> set[int]:
    nums: set[int] = set()
    for _session_day, _hours, audience, description in _attendance_rows(soup):
        if audience not in {f"Group: {group}", "All students"}:
            continue
        if not re.match(r"^(?:лабораторн|лр|лб)", description, re.IGNORECASE):
            continue
        number = lab_number_from_title(description)
        if number is not None:
            nums.add(number)
    return nums


def _matches_subject(course_name: str, subject: str, subjects: dict[str, str]) -> bool:
    def words(name: str) -> str:
        normalized = name.casefold().translate(str.maketrans("єї", "еі", "'’`ʼ"))
        return " ".join(re.findall(r"\w+", normalized))

    course = words(course_name)
    if course == words(subject):
        return True
    scheduled = words(subjects.get(subject, ""))
    # NURE headings can be truncated in the middle of a word.
    return bool(len(course.split()) >= 3 and scheduled.startswith(course))


def _assignment_exists(section: dict, name: str) -> bool:
    return any(
        module.get("module") == "assign"
        and re.match(r"^(?:лабораторн|лр|лб)", title, re.IGNORECASE)
        and lab_number_from_title(title) == lab_number_from_title(name)
        for module in section["modules"]
        if (title := (module.get("name") or "").strip())
    )


def _attendance_exists(
    soup: BeautifulSoup,
    attendance_id: str,
    lab: ScheduledLab,
    group: str,
    name: str,
) -> bool:
    table = soup.select_one("table.generaltable")
    if table is None and not soup.select_one(
        'a[href*="sessions.php"][href*="action=1"]'
    ):
        raise SystemExit(f"Could not verify Attendance activity {attendance_id}.")
    if table is None:
        return False
    day_label = date.fromisoformat(lab.date).strftime("%a %d %b %Y").replace(" 0", " ")
    for session_day, hours, audience, description in _attendance_rows(soup):
        if session_day.replace("Sept", "Sep").replace(" 0", " ") != day_label:
            continue
        if audience != f"Group: {group}":
            continue
        try:
            window = tuple(
                datetime.strptime(
                    value.strip().replace(" ", ""),
                    "%I:%M%p" if ":" in value else "%I%p",
                ).strftime("%H:%M")
                for value in hours.split("-")
            )
        except ValueError:
            window = ()
        same_window = window == (lab.starts_at, lab.ends_at)
        if description == name and same_window:
            return True
        if description == name or same_window:
            raise SystemExit(
                f"{group} has a conflicting attendance session: {description} at {hours}."
            )
    return False


def _load_form(
    client: MoodleClient, path: str, marker: str
) -> tuple[Tag, dict[str, str | int]]:
    soup = BeautifulSoup(client.get_text(path), "lxml")
    form = soup.select_one(f'form.mform:has(input[name="{marker}"])')
    if form is None:
        raise SystemExit(f"Moodle did not return the expected form at {path}.")
    data: dict[str, str | int] = {}
    for field in form.select("input[name], select[name], textarea[name]"):
        name = field["name"]
        kind = field.get("type")
        if field.has_attr("disabled") or kind in {"submit", "button", "reset", "file"}:
            continue
        if kind in {"checkbox", "radio"} and not field.has_attr("checked"):
            continue
        if field.name == "select":
            option = field.select_one("option[selected]")
            if option is None and not field.has_attr("multiple"):
                option = field.select_one("option")
            if option is not None:
                data[name] = option.get("value", "")
        elif field.name == "textarea":
            data[name] = field.get_text()
        else:
            data[name] = field.get("value", "")
    return form, data


def apply_activities(client: MoodleClient, plan: list[LabActivities]) -> None:
    created_assignments: set[tuple[int, int, str]] = set()
    for target in plan:
        if not target.attendance_exists:
            _create_attendance(client, target)
        key = (target.course_id, target.section_number, target.name)
        if key in created_assignments:
            continue
        if target.assignment_exists or _live_assignment_exists(client, target):
            created_assignments.add(key)
            continue
        _create_assignment(client, target)
        created_assignments.add(key)


def _live_assignment_exists(client: MoodleClient, target: LabActivities) -> bool:
    html = client.get_text(f"/course/view.php?id={target.course_id}")
    sections = client.get_course_sections(target.course_id, html)
    return any(
        int(section["number"]) == target.section_number
        and _assignment_exists(section, target.name)
        for section in sections
    )


def _create_attendance(client: MoodleClient, target: LabActivities) -> None:
    path = f"/mod/attendance/sessions.php?id={target.attendance_id}&action=1"
    form, data = _load_form(client, path, "_qf__mod_attendance_form_addsession")
    groups = [
        option["value"]
        for option in form.select('select[name="groups[]"] option[value]')
        if option.get_text(" ", strip=True) == target.group
    ]
    if len(groups) != 1:
        raise SystemExit(f"Could not uniquely match Attendance group {target.group}.")
    day = date.fromisoformat(target.lab.date)
    start = target.lab.starts_at.split(":")
    end = target.lab.ends_at.split(":")
    data.update(
        {
            "sessiontype": 1,
            "groups[]": groups[0],
            "sessiondate[day]": day.day,
            "sessiondate[month]": day.month,
            "sessiondate[year]": day.year,
            "sestime[starthour]": int(start[0]),
            "sestime[startminute]": int(start[1]),
            "sestime[endhour]": int(end[0]),
            "sestime[endminute]": int(end[1]),
            "sdescription[text]": target.name,
            "submitbutton": "Add",
        }
    )
    data.pop("addmultiply", None)
    client.post_form(
        "/mod/attendance/sessions.php", data, referer=client.base_url + path
    )
    soup = _attendance_manage_soup(client, target.attendance_id)
    if not _attendance_exists(
        soup, target.attendance_id, target.lab, target.group, target.name
    ):
        raise SystemExit(
            f"Moodle did not confirm attendance creation for {target.group}."
        )


def _create_assignment(client: MoodleClient, target: LabActivities) -> None:
    path = (
        f"/course/modedit.php?add=assign&course={target.course_id}"
        f"&section={target.section_number}&return=0&sr=0"
    )
    _, data = _load_form(client, path, "_qf__mod_assign_mod_form")
    day = date.fromisoformat(target.lab.date)
    hour, minute = map(int, target.lab.starts_at.split(":"))
    data.update(
        {
            "name": target.name,
            "grade[modgrade_point]": 100,
            "assignsubmission_file_enabled": 1,
            "allowsubmissionsfromdate[enabled]": 1,
            "allowsubmissionsfromdate[day]": day.day,
            "allowsubmissionsfromdate[month]": day.month,
            "allowsubmissionsfromdate[year]": day.year,
            "allowsubmissionsfromdate[hour]": hour,
            "allowsubmissionsfromdate[minute]": minute,
            "submitbutton2": "Save and return to course",
        }
    )
    for field in ("duedate", "cutoffdate", "gradingduedate"):
        data.pop(f"{field}[enabled]", None)
    client.post_form("/course/modedit.php", data, referer=client.base_url + path)
    if not _live_assignment_exists(client, target):
        raise SystemExit(
            f"Moodle did not confirm assignment creation for {target.group}."
        )
