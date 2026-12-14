"""Submit numeric grades to Moodle assign gradebook."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from bs4 import BeautifulSoup
from loguru import logger

from nure_dl.client import MoodleClient
from nure_dl.comments import ensure_moodle_ids
from nure_dl.index import SubmissionRecord
from nure_dl.settings import Settings

_GRADE_VALUE_RE = re.compile(r'name="grade"[^>]*value="([^"]*)"')


@dataclass(frozen=True)
class GradeSubmitResult:
    """Outcome of posting a Moodle assignment grade."""

    status: str  # ok | uncertain
    value: str | None
    posted: str
    error: str | None = None


def submit_assignment_grade(
    settings: Settings,
    rec: SubmissionRecord,
    score: float | str,
    *,
    output_dir: Path | None = None,
    notify_student: bool = False,
) -> GradeSubmitResult:
    """Set the Moodle assignment grade for ``rec``.

    Returns ``status=ok`` when the grade field reads back the posted value.
    If the POST may have succeeded but the response or readback is lost, returns
    ``status=uncertain`` so callers can reconcile on resume.
    """
    grade_text = _format_grade(score)
    root = output_dir if output_dir is not None else settings.output_dir

    with MoodleClient(settings.base_url, settings.session) as client:
        assign_id, user_id = ensure_moodle_ids(client, settings, rec, root)
        grade_url = f"/mod/assign/view.php?id={assign_id}&action=grade&userid={user_id}"
        html = client.get_text(grade_url)
        data = _grade_form_payload(html, grade_text, notify_student=notify_student)

        try:
            response = client.post_form(
                "/mod/assign/view.php",
                data,
                referer=f"{settings.base_url}{grade_url}",
                allow_login_redirect=True,
            )
        except SystemExit as exc:
            return GradeSubmitResult(
                status="uncertain",
                value=None,
                posted=grade_text,
                error=f"grade POST aborted (may have saved): {exc}",
            )
        except Exception as exc:  # noqa: BLE001 — timeout / connection after send
            logger.warning(
                "Grade POST lost response for {} / {} (posted {}): {}",
                rec.lab_title,
                rec.student_name,
                grade_text,
                exc,
            )
            return GradeSubmitResult(
                status="uncertain",
                value=None,
                posted=grade_text,
                error=f"grade POST failed or lost response: {exc}",
            )

        if "/login/index.php" in str(response.url) and not any(
            "action=savegradingresult" in str(h.url) for h in response.history
        ):
            # POST may still have reached Moodle before the session dropped.
            return GradeSubmitResult(
                status="uncertain",
                value=None,
                posted=grade_text,
                error=(
                    "redirected to login while saving grade "
                    "(session may have expired; grade may or may not have saved)"
                ),
            )

        try:
            verify = client.get_text(grade_url)
            stored = _read_grade_value(verify)
        except SystemExit as exc:
            logger.warning(
                "Grade POST finished but verify hit login/session for {} / {}: {}",
                rec.lab_title,
                rec.student_name,
                exc,
            )
            return GradeSubmitResult(
                status="uncertain",
                value=None,
                posted=grade_text,
                error=f"verify aborted after POST: {exc}",
            )
        except Exception as exc:  # noqa: BLE001 — network/timeout after POST
            logger.warning(
                "Grade POST finished but verify raised for {} / {} (posted {}): {}",
                rec.lab_title,
                rec.student_name,
                grade_text,
                exc,
            )
            return GradeSubmitResult(
                status="uncertain",
                value=None,
                posted=grade_text,
                error=f"verify request failed after POST: {exc}",
            )

        if stored is None:
            logger.warning(
                "Grade POST finished but readback empty for {} / {} (posted {})",
                rec.lab_title,
                rec.student_name,
                grade_text,
            )
            return GradeSubmitResult(
                status="uncertain",
                value=None,
                posted=grade_text,
                error="could not read grade field back after POST",
            )
        if abs(float(stored) - float(grade_text)) > 0.001:
            logger.warning(
                "Grade readback mismatch for {} / {}: wanted {}, DL shows {}",
                rec.lab_title,
                rec.student_name,
                grade_text,
                stored,
            )
            return GradeSubmitResult(
                status="uncertain",
                value=stored,
                posted=grade_text,
                error=f"wanted {grade_text}, DL shows {stored}",
            )
        logger.info(
            "Graded {} / {} → {} (assign={} user={})",
            rec.lab_title,
            rec.student_name,
            stored,
            assign_id,
            user_id,
        )
        return GradeSubmitResult(status="ok", value=stored, posted=grade_text)


def _format_grade(score: float | str) -> str:
    text = str(score).strip().replace(",", ".")
    if not text:
        raise SystemExit("Grade score is empty.")
    try:
        value = float(text)
    except ValueError as exc:
        raise SystemExit(f"Invalid grade score: {score!r}") from exc
    if value < 0:
        raise SystemExit(f"Grade score must be ≥ 0, got {value}")
    if value == int(value):
        return str(int(value))
    return str(value)


def _grade_form_payload(
    html: str,
    grade_text: str,
    *,
    notify_student: bool,
) -> dict[str, str | int]:
    soup = BeautifulSoup(html, "lxml")
    form = next(
        (
            f
            for f in soup.select("form")
            if f.select_one('input[name="grade"]')
            and f.select_one('input[name="action"][value="submitgrade"]')
        ),
        None,
    )
    if form is None:
        raise SystemExit("Could not find Moodle grade form on assign grade page.")

    data: dict[str, str | int] = {}
    for el in form.select("input, textarea, select"):
        name = el.get("name")
        if not name or el.get("type") in {"submit", "button", "image"}:
            continue
        if el.name == "select":
            opt = el.select_one("option[selected]") or el.select_one("option")
            data[name] = opt.get("value", "") if opt else ""
        elif el.get("type") == "checkbox":
            if name == "sendstudentnotifications":
                continue
            if el.has_attr("checked"):
                data[name] = el.get("value", "1")
        elif el.get("type") == "radio":
            if el.has_attr("checked"):
                data[name] = el.get("value", "")
        elif el.name == "textarea":
            data[name] = el.get_text()
        else:
            data[name] = el.get("value") or ""

    data["grade"] = grade_text
    data["action"] = "submitgrade"
    data["savegrade"] = "Save changes"
    if notify_student:
        data["sendstudentnotifications"] = "1"
    else:
        data.pop("sendstudentnotifications", None)
    return data


def _read_grade_value(html: str) -> str | None:
    match = _GRADE_VALUE_RE.search(html)
    if match:
        return match.group(1)
    soup = BeautifulSoup(html, "lxml")
    el = soup.select_one('input#id_grade, input[name="grade"]')
    if el is None:
        return None
    return el.get("value")
