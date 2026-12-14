"""Post comments to Moodle assign submission comment threads."""

from __future__ import annotations

import html as html_lib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from bs4 import BeautifulSoup
from loguru import logger

from nure_dl.client import MoodleClient
from nure_dl.course import discover_labs
from nure_dl.index import SubmissionRecord, load_index, save_index
from nure_dl.models import LabAssignment
from nure_dl.settings import Settings

_COMMENT_INIT_RE = re.compile(r"M\.core_comment\.init\(Y,\s*(\{[^}]+\})")
_SESSKEY_RE = re.compile(r'"sesskey":"([^"]+)"')
# Moodle core emits camelCase userId in M.cfg (page_requirements_manager).
_MCFG_USERID_RE = re.compile(
    r"M\.cfg\s*=\s*\{.*?[\"']userId[\"']\s*:\s*[\"']?(\d+)",
    re.DOTALL,
)
_MCFG_USERID_LEGACY_RE = re.compile(
    r"M\.cfg\s*=\s*\{.*?[\"']userid[\"']\s*:\s*[\"']?(\d+)",
    re.DOTALL,
)


@dataclass(frozen=True)
class CommentTarget:
    assign_id: str
    moodle_user_id: str
    itemid: int
    contextid: int
    courseid: int
    component: str
    area: str
    client_id: str
    sesskey: str
    viewer_userid: str


@dataclass(frozen=True)
class CommentSubmitResult:
    """Outcome of posting or reconciling a Moodle submission comment."""

    status: str  # ok | uncertain | missing | fail
    id: str | None
    posted: str
    error: str | None = None
    # None = no usable pre-POST snapshot (do not reconcile; retry post).
    # () = snapshot succeeded and the thread was empty.
    known_ids: tuple[str, ...] | None = None
    author_userid: str | None = None


def post_submission_comment(
    settings: Settings,
    rec: SubmissionRecord,
    content: str,
    *,
    output_dir: Path | None = None,
) -> CommentSubmitResult:
    """Post ``content`` to the submission comments area for ``rec`` on DL.

    Snapshots existing comment ids before the POST. Returns ``status=ok`` when
    Moodle returns a comment id. If the POST may have succeeded but the response
    is lost, returns ``status=uncertain`` with ``known_ids`` / ``author_userid``
    so callers can reconcile a *new* comment from this author before retrying.

    Comment creation uses a single HTTP attempt (no automatic 502/504 retries)
    so a stored-but-gateway-failed POST is not duplicated inside one command.
    """
    text = content.strip()
    if not text:
        raise SystemExit("Comment text is empty.")

    with MoodleClient(settings.base_url, settings.session) as client:
        assign_id, user_id = ensure_moodle_ids(client, settings, rec, output_dir)
        target = load_comment_target(client, assign_id, user_id)
        try:
            before = _fetch_comment_list(client, target)
        except Exception as exc:  # noqa: BLE001 — no POST yet; safe to retry
            logger.warning(
                "Pre-POST comment snapshot failed for {} / {}: {}",
                rec.lab_title,
                rec.student_name,
                exc,
            )
            return CommentSubmitResult(
                status="fail",
                id=None,
                posted=text,
                error=f"pre-POST snapshot failed (no comment sent): {exc}",
                known_ids=None,
                author_userid=target.viewer_userid,
            )
        known_ids = tuple(
            str(item["id"]) for item in before if item.get("id") is not None
        )
        payload = {
            "sesskey": target.sesskey,
            "action": "add",
            "client_id": target.client_id,
            "itemid": target.itemid,
            "area": target.area,
            "courseid": target.courseid,
            "contextid": target.contextid,
            "component": target.component,
            "content": text,
        }
        try:
            response = client.post_form(
                "/comment/comment_ajax.php",
                payload,
                allow_login_redirect=True,
                max_retries=1,
            )
        except SystemExit as exc:
            return CommentSubmitResult(
                status="uncertain",
                id=None,
                posted=text,
                error=f"comment POST aborted (may have saved): {exc}",
                known_ids=known_ids,
                author_userid=target.viewer_userid,
            )
        except Exception as exc:  # noqa: BLE001 — timeout / 502 / connection after send
            logger.warning(
                "Comment POST lost response for {} / {}: {}",
                rec.lab_title,
                rec.student_name,
                exc,
            )
            return CommentSubmitResult(
                status="uncertain",
                id=None,
                posted=text,
                error=f"comment POST failed or lost response: {exc}",
                known_ids=known_ids,
                author_userid=target.viewer_userid,
            )

        if "/login/index.php" in str(response.url):
            return CommentSubmitResult(
                status="uncertain",
                id=None,
                posted=text,
                error=(
                    "redirected to login while posting comment "
                    "(session may have expired; comment may or may not have saved)"
                ),
                known_ids=known_ids,
                author_userid=target.viewer_userid,
            )

        try:
            data = response.json()
        except json.JSONDecodeError as exc:
            return CommentSubmitResult(
                status="uncertain",
                id=None,
                posted=text,
                error=f"comment API returned non-JSON after POST: {exc}",
                known_ids=known_ids,
                author_userid=target.viewer_userid,
            )
        if not isinstance(data, dict) or "id" not in data:
            return CommentSubmitResult(
                status="uncertain",
                id=None,
                posted=text,
                error=f"unexpected comment API response: {data!r}",
                known_ids=known_ids,
                author_userid=target.viewer_userid,
            )
        comment_id = str(data["id"])
        logger.info(
            "Posted comment id={} on {} / {} (user {})",
            comment_id,
            rec.lab_title,
            rec.student_name,
            user_id,
        )
        return CommentSubmitResult(
            status="ok",
            id=comment_id,
            posted=text,
            known_ids=known_ids,
            author_userid=target.viewer_userid,
        )


def snapshot_submission_comments(
    settings: Settings,
    rec: SubmissionRecord,
    *,
    output_dir: Path | None = None,
) -> CommentSubmitResult:
    """List current submission comment ids and the logged-in grader userid.

    Used to persist a pre-POST receipt (``attempting``) before calling
    ``post_submission_comment``, so a crash after Moodle accepts the write can
    still reconcile without duplicating.
    """
    try:
        with MoodleClient(settings.base_url, settings.session) as client:
            assign_id, user_id = ensure_moodle_ids(client, settings, rec, output_dir)
            target = load_comment_target(client, assign_id, user_id)
            comments = _fetch_comment_list(client, target)
    except SystemExit as exc:
        return CommentSubmitResult(
            status="fail",
            id=None,
            posted="",
            error=f"comment snapshot aborted: {exc}",
            known_ids=None,
            author_userid=None,
        )
    except Exception as exc:  # noqa: BLE001
        return CommentSubmitResult(
            status="fail",
            id=None,
            posted="",
            error=f"comment snapshot failed: {exc}",
            known_ids=None,
            author_userid=None,
        )
    known_ids = tuple(
        str(item["id"]) for item in comments if item.get("id") is not None
    )
    return CommentSubmitResult(
        status="ok",
        id=None,
        posted="",
        known_ids=known_ids,
        author_userid=target.viewer_userid,
    )


def find_submission_comment(
    settings: Settings,
    rec: SubmissionRecord,
    content: str,
    *,
    output_dir: Path | None = None,
    known_ids: tuple[str, ...] | list[str] | None = None,
    author_userid: str | None = None,
) -> CommentSubmitResult:
    """Look for the comment created by an uncertain POST attempt.

    Matches only a comment whose id is **not** in ``known_ids`` (snapshot from
    before the attempt), whose author is ``author_userid`` (logged-in grader),
    and whose normalized text equals ``content``. Older identical feedback from
    a prior grading attempt is ignored.
    """
    text = content.strip()
    if not text:
        raise SystemExit("Comment text is empty.")
    if known_ids is None:
        raise SystemExit(
            "find_submission_comment requires known_ids from the pre-POST snapshot "
            "(pre-POST snapshot failures must retry the post, not reconcile)"
        )
    if not author_userid or not str(author_userid).strip():
        raise SystemExit(
            "find_submission_comment requires author_userid of the posting session"
        )
    needle = _normalize_plain_comment(text)
    known = {str(item) for item in known_ids}
    author = str(author_userid).strip()

    try:
        with MoodleClient(settings.base_url, settings.session) as client:
            assign_id, user_id = ensure_moodle_ids(client, settings, rec, output_dir)
            target = load_comment_target(client, assign_id, user_id)
            comments = _fetch_comment_list(client, target)
    except SystemExit as exc:
        return CommentSubmitResult(
            status="uncertain",
            id=None,
            posted=text,
            error=f"comment lookup aborted: {exc}",
            known_ids=tuple(known_ids),
            author_userid=author,
        )
    except Exception as exc:  # noqa: BLE001
        return CommentSubmitResult(
            status="uncertain",
            id=None,
            posted=text,
            error=f"comment lookup failed: {exc}",
            known_ids=tuple(known_ids),
            author_userid=author,
        )

    # Moodle returns newest-first; pick the first new match from this author.
    for item in comments:
        comment_id = item.get("id")
        raw = item.get("content")
        if comment_id is None or raw is None:
            continue
        cid = str(comment_id)
        if cid in known:
            continue
        item_author = str(item.get("userid") or "").strip()
        if item_author != author:
            continue
        if _normalize_rendered_comment(str(raw)) != needle:
            continue
        return CommentSubmitResult(
            status="ok",
            id=cid,
            posted=text,
            known_ids=tuple(known_ids),
            author_userid=author,
        )
    return CommentSubmitResult(
        status="missing",
        id=None,
        posted=text,
        error="new comment from author not found on Moodle",
        known_ids=tuple(known_ids),
        author_userid=author,
    )


def load_comment_target(
    client: MoodleClient,
    assign_id: str,
    moodle_user_id: str,
) -> CommentTarget:
    html = client.get_text(
        f"/mod/assign/view.php?id={assign_id}&action=grade&userid={moodle_user_id}"
    )
    sesskey_m = _SESSKEY_RE.search(html)
    inits = [json.loads(m.group(1)) for m in _COMMENT_INIT_RE.finditer(html)]
    init = next(
        (c for c in inits if c.get("component") == "assignsubmission_comments"),
        inits[0] if inits else None,
    )
    viewer = _viewer_userid_from_html(html)
    if sesskey_m is None or init is None or viewer is None:
        raise SystemExit(
            f"Could not find submission comments UI for assign={assign_id} "
            f"user={moodle_user_id}. Check MoodleSession / permissions."
        )
    return CommentTarget(
        assign_id=assign_id,
        moodle_user_id=moodle_user_id,
        itemid=int(init["itemid"]),
        contextid=int(init["contextid"]),
        courseid=int(init["courseid"]),
        component=str(init["component"]),
        area=str(init.get("commentarea") or init.get("area") or "submission_comments"),
        client_id=str(init["client_id"]),
        sesskey=sesskey_m.group(1),
        viewer_userid=viewer,
    )


def ensure_moodle_ids(
    client: MoodleClient,
    settings: Settings,
    rec: SubmissionRecord,
    output_dir: Path | None,
) -> tuple[str, str]:
    assign_id = (rec.assign_id or "").strip()
    user_id = (rec.moodle_user_id or "").strip()
    if assign_id and user_id:
        return assign_id, user_id

    logger.info(
        "Index missing assign/user for {} — resolving on DL from group/lab/name…",
        rec.id,
    )
    assign_id, user_id = resolve_assign_and_user(client, settings, rec)
    root = output_dir if output_dir is not None else settings.output_dir
    _persist_moodle_ids(root, rec.id, assign_id, user_id)
    return assign_id, user_id


def resolve_assign_and_user(
    client: MoodleClient,
    settings: Settings,
    rec: SubmissionRecord,
) -> tuple[str, str]:
    labs = _find_matching_labs(client, settings, rec)
    if not labs:
        raise SystemExit(
            f"Could not match lab «{rec.lab_title}» / group «{rec.group}» on DL. "
            "Re-run `download` so submissions.json keeps assign_id."
        )
    needle = _norm_name(rec.student_name)
    for lab in labs:
        user_id = _find_participant_id(client, lab, needle, rec.student_email)
        if user_id is None:
            user_id = _find_user_on_grading(
                client, settings, lab, needle, rec.student_email
            )
        if user_id:
            return lab.assign_id, user_id
    raise SystemExit(
        f"Could not find student «{rec.student_name}» on grading tables for "
        f"«{rec.lab_title}». Re-run `download` or check the name on DL."
    )


def _fetch_comment_list(
    client: MoodleClient,
    target: CommentTarget,
) -> list[dict]:
    comments: list[dict] = []
    page = 0
    while page <= 20:
        payload = {
            "sesskey": target.sesskey,
            "action": "get",
            "client_id": target.client_id,
            "itemid": target.itemid,
            "area": target.area,
            "courseid": target.courseid,
            "contextid": target.contextid,
            "component": target.component,
            "page": page,
        }
        response = client.post_form(
            "/comment/comment_ajax.php",
            payload,
            allow_login_redirect=True,
        )
        if "/login/index.php" in str(response.url):
            raise SystemExit(
                "Redirected to login while listing comments — MoodleSession expired."
            )
        data = response.json()
        if not isinstance(data, dict):
            raise SystemExit(f"Unexpected comment list response: {data!r}")
        if data.get("error"):
            raise SystemExit(f"Comment list error: {data.get('error')}")
        batch = data.get("list") or []
        if not isinstance(batch, list):
            raise SystemExit(f"Unexpected comment list payload: {data!r}")
        comments.extend(item for item in batch if isinstance(item, dict))
        count = data.get("count")
        if not batch:
            break
        if isinstance(count, int) and len(comments) >= count:
            break
        page += 1
    return comments


def _viewer_userid_from_html(html: str) -> str | None:
    match = _MCFG_USERID_RE.search(html)
    if match:
        return match.group(1)
    legacy = _MCFG_USERID_LEGACY_RE.search(html)
    if legacy:
        return legacy.group(1)
    return None


def _normalize_plain_comment(value: str) -> str:
    """Normalize grader-submitted plain text (angle brackets are literal)."""
    plain = html_lib.unescape(value)
    return re.sub(r"\s+", " ", plain).casefold().strip()


_BLOCK_BREAK_TAGS = frozenset(
    {
        "address",
        "article",
        "aside",
        "blockquote",
        "br",
        "div",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "hr",
        "li",
        "p",
        "pre",
        "section",
        "tr",
    }
)


def _normalize_rendered_comment(value: str) -> str:
    """Normalize Moodle ``format_text`` HTML from the comment list API.

    Inline markup (links, strong, …) must not inject spaces before punctuation.
    Block boundaries and ``<br>`` still become whitespace separators.
    """
    soup = BeautifulSoup(value, "lxml")
    chunks: list[str] = []

    def walk(node: object) -> None:
        if isinstance(node, str):
            chunks.append(str(node))
            return
        name = getattr(node, "name", None)
        if name == "br":
            chunks.append("\n")
            return
        children = getattr(node, "children", None)
        if children is None:
            return
        for child in children:
            walk(child)
        if name in _BLOCK_BREAK_TAGS:
            chunks.append("\n")

    root = soup.body if soup.body is not None else soup
    walk(root)
    plain = html_lib.unescape("".join(chunks))
    return re.sub(r"\s+", " ", plain).casefold().strip()


def _find_matching_labs(
    client: MoodleClient,
    settings: Settings,
    rec: SubmissionRecord,
) -> list[LabAssignment]:
    title_n = _norm_name(rec.lab_title)
    group_n = _norm_name(rec.group)
    course_n = _norm_name(rec.course_name)
    by_group_title: list[LabAssignment] = []
    preferred: list[LabAssignment] = []
    for course_id in settings.course_ids:
        labs, fullname, shortname = discover_labs(client, course_id)
        for lab in labs:
            if group_n and _norm_name(lab.group) != group_n:
                continue
            if title_n and _norm_name(lab.title) != title_n:
                continue
            by_group_title.append(lab)
            course_keys = {
                _norm_name(lab.course_name),
                _norm_name(fullname or ""),
                _norm_name(shortname or ""),
                str(course_id),
            }
            if (
                not course_n
                or course_n in course_keys
                or any(course_n in key for key in course_keys if key)
            ):
                preferred.append(lab)
    return preferred or by_group_title


def _find_participant_id(
    client: MoodleClient,
    lab: LabAssignment,
    student_name_n: str,
    student_email: str,
) -> str | None:
    email_n = (student_email or "").casefold().strip()
    matches: set[str] = set()
    for participant in client.get_assignment_participants(lab.assign_id):
        user_id = str(participant.get("id"))
        if not user_id.isdecimal() or int(user_id) == 0:
            continue
        if email_n:
            matches_email = (
                participant.get("email") or ""
            ).casefold().strip() == email_n
            if matches_email:
                matches.add(user_id)
        elif (
            student_name_n
            and _norm_name(participant.get("fullname") or "") == student_name_n
        ):
            matches.add(user_id)
    return next(iter(matches)) if len(matches) == 1 else None


def _find_user_on_grading(
    client: MoodleClient,
    settings: Settings,
    lab: LabAssignment,
    student_name_n: str,
    student_email: str,
) -> str | None:
    email_n = (student_email or "").casefold().strip()
    page = 0
    while page <= 50:
        url = (
            f"{settings.base_url.rstrip('/')}/mod/assign/view.php"
            f"?id={lab.assign_id}&action=grading&perpage=100&page={page}"
        )
        html = client.get_text(url)
        soup = BeautifulSoup(html, "lxml")
        table = soup.select_one("table.generaltable") or soup.select_one(
            "table.flexible"
        )
        if table is None:
            return None
        for tr in table.select("tr"):
            if not tr.select("td"):
                continue
            uid = _row_user_id(tr)
            if not uid:
                continue
            name = _row_student_name(tr)
            email_el = tr.select_one("td.email")
            email = email_el.get_text(" ", strip=True) if email_el else ""
            if email_n and email.casefold().strip() == email_n:
                return uid
            if student_name_n and _norm_name(name) == student_name_n:
                return uid
        if not _has_next_grading_page(html):
            break
        page += 1
    return None


def _persist_moodle_ids(
    output_dir: Path,
    submission_id: str,
    assign_id: str,
    user_id: str,
) -> None:
    records = load_index(output_dir)
    rec = records.get(submission_id)
    if rec is None:
        return
    rec.assign_id = assign_id
    rec.moodle_user_id = user_id
    save_index(output_dir, records)
    logger.info(
        "Updated index {} with assign={} user={}", submission_id, assign_id, user_id
    )


def _row_user_id(tr) -> str | None:
    cell = tr.select_one("td.username")
    if cell is None:
        return None
    for anchor in cell.select('a[href*="/user/view.php"]'):
        match = re.search(r"[?&]id=(\d+)", anchor.get("href", ""))
        if match:
            return match.group(1)
    return None


def _row_student_name(tr) -> str:
    cell = tr.select_one("td.username")
    if cell is None:
        return ""
    initials = cell.select_one(".userinitials")
    if initials is not None:
        for attr in ("title", "aria-label"):
            label = (initials.get(attr) or "").strip()
            if label:
                return label
    for anchor in cell.select('a[href*="/user/view.php"]'):
        for span in anchor.select(".userinitials"):
            span.extract()
        text = anchor.get_text(" ", strip=True)
        if text:
            return text
    return cell.get_text(" ", strip=True)


def _has_next_grading_page(html: str) -> bool:
    return any(
        a.get_text(strip=True) in {"Next", "Наступна", "»"}
        for a in BeautifulSoup(html, "lxml").select("a[href*='action=grading']")
    )


def _norm_name(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").casefold().strip())
