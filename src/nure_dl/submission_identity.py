"""Verify a local submission still matches the live Moodle attempt."""

from __future__ import annotations

import hashlib
import re
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from loguru import logger

from nure_dl.client import MoodleClient
from nure_dl.comments import ensure_moodle_ids
from nure_dl.grading import grading_url, has_next_page, parse_ungraded_files
from nure_dl.index import SubmissionRecord, moodle_file_id_from_url
from nure_dl.settings import Settings

_PLUGINFILE_RE = re.compile(
    r'href="([^"]*pluginfile\.php[^"]*assignsubmission_file[^"]*)"',
    re.IGNORECASE,
)

# matched = live content equals expected
# mismatch = live content retrieved and differs (confirmed replacement)
# inconclusive = could not find or download live file (keep draft resumable)
IdentityVerdict = str  # matched | mismatch | inconclusive


@dataclass(frozen=True)
class SubmissionIdentity:
    matched: bool
    verdict: IdentityVerdict
    expected_sha256: str
    live_sha256s: tuple[str, ...]
    live_moodle_file_ids: tuple[str, ...]
    source: str
    error: str | None = None


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def verify_submission_identity(
    settings: Settings,
    rec: SubmissionRecord,
    *,
    expected_sha256: str,
    output_dir: Path | None = None,
) -> SubmissionIdentity:
    """Compare prepare-time content hash to files currently on the grade page.

    Moodle submission-area / ``submission_files`` ids can stay stable when a
    student replaces the report in-place, so content hash is the authority.
    Uses ``action=grade`` (includes already-graded attempts) and falls back to
    the requiregrading table for file links.

    ``verdict`` is ``matched``, ``mismatch`` (confirmed different content), or
    ``inconclusive`` when the live file cannot be retrieved — callers must not
    treat inconclusive as superseded.
    """
    expected = expected_sha256.strip().lower()
    if not expected:
        return SubmissionIdentity(
            matched=False,
            verdict="inconclusive",
            expected_sha256=expected,
            live_sha256s=(),
            live_moodle_file_ids=(),
            source="none",
            error="missing expected_sha256",
        )

    root = output_dir if output_dir is not None else settings.output_dir
    try:
        with MoodleClient(settings.base_url, settings.session) as client:
            assign_id, user_id = ensure_moodle_ids(client, settings, rec, root)
            urls, file_ids, source = _live_pluginfile_urls(
                client, settings.base_url, assign_id, user_id
            )
            if not urls:
                return SubmissionIdentity(
                    matched=False,
                    verdict="inconclusive",
                    expected_sha256=expected,
                    live_sha256s=(),
                    live_moodle_file_ids=tuple(file_ids),
                    source=source,
                    error="live attempt unknown",
                )

            live_hashes: list[str] = []
            download_errors = 0
            with tempfile.TemporaryDirectory(prefix="nure-live-") as tmp:
                tmp_dir = Path(tmp)
                for index, url in enumerate(urls):
                    dest = tmp_dir / f"live-{index}.bin"
                    try:
                        client.download(url, dest)
                        live_hashes.append(sha256_file(dest))
                    except Exception as exc:  # noqa: BLE001 — try other links
                        download_errors += 1
                        logger.warning(
                            "Could not download live submission {}: {}", url, exc
                        )
    except SystemExit as exc:
        return SubmissionIdentity(
            matched=False,
            verdict="inconclusive",
            expected_sha256=expected,
            live_sha256s=(),
            live_moodle_file_ids=(),
            source="none",
            error=f"live lookup aborted: {exc}",
        )
    except Exception as exc:  # noqa: BLE001
        return SubmissionIdentity(
            matched=False,
            verdict="inconclusive",
            expected_sha256=expected,
            live_sha256s=(),
            live_moodle_file_ids=(),
            source="none",
            error=f"live lookup failed: {exc}",
        )

    if not live_hashes:
        return SubmissionIdentity(
            matched=False,
            verdict="inconclusive",
            expected_sha256=expected,
            live_sha256s=(),
            live_moodle_file_ids=tuple(file_ids),
            source=source,
            error="live download failed"
            + (f" ({download_errors} link(s))" if download_errors else ""),
        )

    matched = expected in {item.lower() for item in live_hashes}
    if matched:
        return SubmissionIdentity(
            matched=True,
            verdict="matched",
            expected_sha256=expected,
            live_sha256s=tuple(live_hashes),
            live_moodle_file_ids=tuple(file_ids),
            source=source,
            error=None,
        )
    # Partial download success can miss the reviewed file (e.g. DOCX failed,
    # PDF hashed). Do not treat that as a confirmed replacement.
    if download_errors:
        return SubmissionIdentity(
            matched=False,
            verdict="inconclusive",
            expected_sha256=expected,
            live_sha256s=tuple(live_hashes),
            live_moodle_file_ids=tuple(file_ids),
            source=source,
            error=(
                "content hash not among downloaded files "
                f"({download_errors} download(s) failed)"
            ),
        )
    return SubmissionIdentity(
        matched=False,
        verdict="mismatch",
        expected_sha256=expected,
        live_sha256s=tuple(live_hashes),
        live_moodle_file_ids=tuple(file_ids),
        source=source,
        error="content hash mismatch",
    )


def submission_identity_as_dict(result: SubmissionIdentity) -> dict:
    return asdict(result)


def _live_pluginfile_urls(
    client: MoodleClient,
    base_url: str,
    assign_id: str,
    user_id: str,
) -> tuple[list[str], list[str], str]:
    grade_html = client.get_text(
        f"/mod/assign/view.php?id={assign_id}&action=grade&userid={user_id}"
    )
    grade_urls = _pluginfile_urls_from_html(grade_html, base_url)
    grade_ids = _file_ids_from_urls(grade_urls)
    if grade_urls:
        return grade_urls, grade_ids, "grade_page"

    queue_urls: list[str] = []
    queue_ids: list[str] = []
    page = 0
    while True:
        html = client.get_text(grading_url(base_url, assign_id, page=page))
        for item in parse_ungraded_files(html, base_url):
            if item.moodle_user_id != user_id or not item.url:
                continue
            queue_urls.append(item.url)
            if item.moodle_file_id:
                queue_ids.append(item.moodle_file_id)
        if not has_next_page(html):
            break
        page += 1
        if page > 50:
            break
    if queue_urls:
        return queue_urls, list(dict.fromkeys(queue_ids)), "requiregrading"
    return [], [], "none"


def _pluginfile_urls_from_html(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    urls: list[str] = []
    for anchor in soup.select('a[href*="pluginfile.php"]'):
        href = (anchor.get("href") or "").replace("&amp;", "&")
        if "assignsubmission_file" not in href and "submission_files" not in href:
            continue
        urls.append(urljoin(base_url.rstrip("/") + "/", href))
    if urls:
        return list(dict.fromkeys(urls))
    found = [
        urljoin(base_url.rstrip("/") + "/", match.group(1).replace("&amp;", "&"))
        for match in _PLUGINFILE_RE.finditer(html)
    ]
    return list(dict.fromkeys(found))


def _file_ids_from_urls(urls: list[str]) -> list[str]:
    ids: list[str] = []
    for url in urls:
        file_id = moodle_file_id_from_url(url)
        if file_id:
            ids.append(file_id)
    return list(dict.fromkeys(ids))
