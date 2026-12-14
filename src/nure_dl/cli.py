from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, replace
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from loguru import logger

from nure_dl.activities import apply_activities, plan_activities
from nure_dl.clean import (
    clean_graded_submissions,
    clean_result_as_dict,
    purge_local_submission,
)
from nure_dl.client import MoodleClient
from nure_dl.comments import (
    find_submission_comment,
    post_submission_comment,
    snapshot_submission_comments,
)
from nure_dl.dump import dump_report
from nure_dl.grade import prepare_grade, print_prep, save_grade_result
from nure_dl.grade_cap import (
    apply_grade_cap,
    compute_grade_cap,
    grade_cap_as_dict,
    grade_cap_for_submission,
)
from nure_dl.grade_status import check_grade_status, grade_status_as_dict
from nure_dl.index import get_submission, load_index, reindex_from_disk
from nure_dl.mark import submit_assignment_grade
from nure_dl.schedule import (
    ensure_lab_held_date,
    held_path,
    lab_number_from_title,
    load_parsed_schedule,
    scheduled_labs,
    write_parsed_schedule,
)
from nure_dl.service import download_ungraded
from nure_dl.settings import load_settings
from nure_dl.submission_identity import (
    submission_identity_as_dict,
    verify_submission_identity,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="ХНУРЕ DL helpers: download, index, dump, grade submissions."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    download = sub.add_parser(
        "download",
        help="Download ungraded submissions and index them under downloads/",
    )
    download.add_argument(
        "--course-id",
        type=int,
        action="append",
        default=None,
        help="Course id (repeatable). Overrides MOODLE_COURSE_IDS from .env",
    )
    download.add_argument(
        "--output",
        default=None,
        help="Override output directory (default: downloads/)",
    )
    download.add_argument(
        "--group",
        default=None,
        help="Only labs whose group name contains this substring",
    )
    download.add_argument(
        "--dry-run",
        action="store_true",
        help="List destination paths without downloading",
    )
    download.add_argument(
        "--force",
        action="store_true",
        help="Re-download even when the local file already exists",
    )
    download.add_argument(
        "--all-groups",
        action="store_true",
        help="Include Moodle groups not on the teacher schedule (default: schedule only)",
    )

    clean = sub.add_parser(
        "clean-graded",
        help="Delete local files for submissions already graded on Moodle",
    )
    clean.add_argument(
        "--output",
        default=None,
        help="Downloads root containing submissions.json",
    )
    clean.add_argument(
        "--group",
        default=None,
        help="Only submissions whose group name contains this substring",
    )
    clean.add_argument(
        "--lab",
        type=int,
        default=None,
        help="Only this lab number (from lab title)",
    )
    clean.add_argument(
        "--dry-run",
        action="store_true",
        help="List graded locals without deleting",
    )
    clean.add_argument(
        "--exclude-id",
        action="append",
        default=[],
        metavar="ID",
        help="Keep this submission id even when Moodle shows graded (repeatable)",
    )
    clean.add_argument(
        "--protect-evaluate-runs",
        action=argparse.BooleanOptionalAction,
        default=True,
        help=(
            "Keep ids with local/evaluate/runs/*/publish.json still awaiting "
            "review/publishing or with moodle_comment pending/fail "
            "(default: on; use --no-protect-evaluate-runs to disable)"
        ),
    )
    clean.add_argument("--json", action="store_true", help="Machine-readable JSON")

    refresh = sub.add_parser(
        "refresh",
        help="Re-download all currently ungraded Moodle submissions (force)",
    )
    refresh.add_argument(
        "--course-id",
        type=int,
        action="append",
        default=None,
        help="Course id (repeatable). Overrides MOODLE_COURSE_IDS from .env",
    )
    refresh.add_argument(
        "--output",
        default=None,
        help="Override output directory (default: downloads/)",
    )
    refresh.add_argument(
        "--group",
        default=None,
        help="Only labs whose group name contains this substring",
    )
    refresh.add_argument(
        "--dry-run",
        action="store_true",
        help="List destination paths without downloading",
    )
    refresh.add_argument(
        "--all-groups",
        action="store_true",
        help="Include Moodle groups not on the teacher schedule (default: schedule only)",
    )

    dump = sub.add_parser(
        "dump",
        help="Write report text.txt + images/ for reading (no grading)",
    )
    dump.add_argument("path", type=Path, help="PDF or DOCX report")
    dump.add_argument(
        "-o",
        "--out",
        type=Path,
        default=Path("/tmp/nure-report-dump"),
        help="Output directory (default: /tmp/nure-report-dump)",
    )

    grade = sub.add_parser(
        "grade",
        help="Prepare any cached submission for grading by id (lab-agnostic)",
    )
    grade.add_argument("submission_id", help="Id from submissions.json")
    grade.add_argument(
        "--output",
        default=None,
        help="Downloads root containing submissions.json",
    )
    grade.add_argument(
        "--save",
        type=Path,
        default=None,
        help="Optional JSON file with {summary, tasks:[...]} to store under grades.json",
    )
    grade.add_argument(
        "--score",
        "-s",
        default=None,
        help="If set, submit this numeric grade to Moodle (assignment gradebook)",
    )
    grade.add_argument(
        "--notify",
        action="store_true",
        help="With --score, also send the Moodle grade notification to the student",
    )
    grade.add_argument(
        "--comment",
        "-c",
        default=None,
        help="If set, post this text to the Moodle submission comments section",
    )
    grade.add_argument(
        "--comment-file",
        type=Path,
        default=None,
        help="Read Moodle submission comment text from a file (UTF-8)",
    )
    grade.add_argument(
        "--snapshot-comment",
        action="store_true",
        help=(
            "List current submission comment ids and grader userid "
            "(persist before posting so resume can reconcile). "
            "Incompatible with --score/--save/--notify/--check-comment/--comment*."
        ),
    )
    grade.add_argument(
        "--check-comment",
        action="store_true",
        help=(
            "With --comment/--comment-file, only look up whether that text "
            "already exists on Moodle (reconcile uncertain posts; do not post). "
            "Requires --known-comment-ids and --comment-author-userid. "
            "Incompatible with --score/--save/--notify/--snapshot-comment."
        ),
    )
    grade.add_argument(
        "--known-comment-ids",
        default=None,
        help=(
            "Comma-separated comment ids that existed before an uncertain POST "
            "(required with --check-comment)"
        ),
    )
    grade.add_argument(
        "--comment-author-userid",
        default=None,
        help=("Moodle userid of the grader who posted (required with --check-comment)"),
    )
    grade.add_argument(
        "--keep-local",
        action="store_true",
        help="With --score, keep the local file and dump (default: delete after grading)",
    )

    sched = sub.add_parser(
        "schedule-parse",
        help="Parse local/schedule/*.html into local/schedule/parsed.json",
    )
    sched.add_argument(
        "--schedule-dir",
        type=Path,
        default=None,
        help="Schedule directory (default: local/schedule)",
    )
    sched.add_argument(
        "--html",
        type=Path,
        default=None,
        help="Specific HTML file (default: first *.html in schedule dir)",
    )

    lab_plan = sub.add_parser(
        "lab-plan",
        help="Preview scheduled labs and their attendance windows",
    )
    lab_plan.add_argument("--date", type=date.fromisoformat, help="Date in YYYY-MM-DD")
    lab_plan.add_argument("--schedule-dir", type=Path)
    lab_plan.add_argument(
        "--moodle", action="store_true", help="Check Moodle for existing activities"
    )
    lab_plan.add_argument(
        "--apply", action="store_true", help="Create missing Moodle activities"
    )

    held = sub.add_parser(
        "held-date",
        help="Resolve/cache when a lab was held (uses parsed schedule; before evaluate)",
    )
    held.add_argument(
        "submission_id",
        nargs="?",
        default=None,
        help="Optional submission id — uses its group + lab title",
    )
    held.add_argument("--subject", default="tpks", help="Guidelines subject slug")
    held.add_argument("--lab", type=int, default=None, help="Lab number (1, 2, …)")
    held.add_argument("--group", default=None, help="Group name (e.g. КІУКІ-24-3)")
    held.add_argument(
        "--output",
        default=None,
        help="Downloads root when resolving via submission_id",
    )
    held.add_argument("--json", action="store_true", help="Machine-readable JSON")

    status = sub.add_parser(
        "grade-status",
        help="Check whether a submission is already graded on Moodle (skip if yes)",
    )
    status.add_argument("submission_id", help="Id from submissions.json")
    status.add_argument(
        "--output",
        default=None,
        help="Downloads root containing submissions.json",
    )
    status.add_argument("--json", action="store_true", help="Machine-readable JSON")

    identity = sub.add_parser(
        "submission-identity",
        help="Compare prepare-time content hash to the live Moodle submission file(s)",
    )
    identity.add_argument("submission_id", help="Id from submissions.json")
    identity.add_argument(
        "--sha256",
        required=True,
        help="SHA-256 of the file content captured at prepare/judge time",
    )
    identity.add_argument(
        "--output",
        default=None,
        help="Downloads root containing submissions.json",
    )
    identity.add_argument("--json", action="store_true", help="Machine-readable JSON")

    cap = sub.add_parser(
        "grade-cap",
        help="Max grade from lateness (held-on vs submission date): 100 / 90 / 80",
    )
    cap.add_argument(
        "submission_id",
        nargs="?",
        default=None,
        help="Submission id — uses held-date cache + Moodle file time",
    )
    cap.add_argument(
        "--held", default=None, help="Held-on date YYYY-MM-DD / dd.mm.yyyy"
    )
    cap.add_argument(
        "--submitted",
        default=None,
        help="Submission date YYYY-MM-DD / dd.mm.yyyy (with --held)",
    )
    cap.add_argument("--subject", default="tpks", help="Guidelines subject slug")
    cap.add_argument(
        "--lab", type=int, default=None, help="Lab number when using submission_id"
    )
    cap.add_argument(
        "--score",
        type=float,
        default=None,
        help="Optional task score to clamp under the cap",
    )
    cap.add_argument("--output", default=None, help="Downloads root for submission_id")
    cap.add_argument("--json", action="store_true", help="Machine-readable JSON")

    subs = sub.add_parser(
        "submissions",
        help="List or resolve cached submission ids (from download index)",
    )
    subs.add_argument(
        "submission_id",
        nargs="?",
        default=None,
        help="If set, print that record (path + metadata)",
    )
    subs.add_argument(
        "--output",
        default=None,
        help="Downloads root containing submissions.json",
    )
    subs.add_argument(
        "--json",
        action="store_true",
        help="Machine-readable JSON",
    )
    subs.add_argument(
        "--reindex",
        action="store_true",
        help="Scan downloads/ and register files missing from the index",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    logger.remove()
    logger.add(sys.stderr, level="INFO", format="<level>{message}</level>")

    if args.command == "download":
        _cmd_download(args)
    elif args.command == "clean-graded":
        raise SystemExit(_cmd_clean_graded(args))
    elif args.command == "refresh":
        _cmd_refresh(args)
    elif args.command == "dump":
        dump_report(args.path, args.out)
    elif args.command == "grade":
        raise SystemExit(_cmd_grade(args))
    elif args.command == "schedule-parse":
        raise SystemExit(_cmd_schedule_parse(args))
    elif args.command == "lab-plan":
        _cmd_lab_plan(args)
    elif args.command == "held-date":
        raise SystemExit(_cmd_held_date(args))
    elif args.command == "grade-status":
        raise SystemExit(_cmd_grade_status(args))
    elif args.command == "submission-identity":
        raise SystemExit(_cmd_submission_identity(args))
    elif args.command == "grade-cap":
        raise SystemExit(_cmd_grade_cap(args))
    elif args.command == "submissions":
        raise SystemExit(_cmd_submissions(args))
    else:
        raise SystemExit(f"unknown command: {args.command}")


def _cmd_download(args: argparse.Namespace) -> None:
    settings = load_settings()
    updates: dict = {}
    if args.course_id:
        updates["course_ids"] = tuple(args.course_id)
    if args.output is not None:
        updates["output_dir"] = Path(args.output)
    if updates:
        settings = replace(settings, **updates)

    count = download_ungraded(
        settings,
        dry_run=args.dry_run,
        force=args.force,
        group_filter=args.group,
        respect_schedule=not args.all_groups,
    )
    action = "Would download" if args.dry_run else "Downloaded"
    logger.info(
        "{} {} file(s) from courses {} → {} (index: {}/submissions.json)",
        action,
        count,
        ",".join(str(c) for c in settings.course_ids),
        settings.output_dir.resolve(),
        settings.output_dir.resolve(),
    )


def _cmd_clean_graded(args: argparse.Namespace) -> int:
    settings = load_settings()
    root = Path(args.output) if args.output else settings.output_dir
    result = clean_graded_submissions(
        settings,
        output_dir=root,
        group_filter=args.group,
        lab_filter=args.lab,
        exclude_ids=frozenset(args.exclude_id or ()),
        protect_evaluate_runs=bool(args.protect_evaluate_runs),
        dry_run=args.dry_run,
    )
    if args.json:
        print(json.dumps(clean_result_as_dict(result), ensure_ascii=False, indent=2))
    else:
        print(f"checked:  {result.checked}")
        print(f"graded:   {result.graded}")
        print(f"removed:  {result.removed}{' (dry-run)' if result.dry_run else ''}")
        print(f"kept:     {result.skipped}")
        print(f"errors:   {result.errors}")
        for sid in result.removed_ids:
            print(f"  - {sid}")
    return 1 if result.errors and not result.removed else 0


def _cmd_refresh(args: argparse.Namespace) -> None:
    settings = load_settings()
    updates: dict = {}
    if args.course_id:
        updates["course_ids"] = tuple(args.course_id)
    if args.output is not None:
        updates["output_dir"] = Path(args.output)
    if updates:
        settings = replace(settings, **updates)

    count = download_ungraded(
        settings,
        dry_run=args.dry_run,
        force=True,
        group_filter=args.group,
        respect_schedule=not args.all_groups,
    )
    action = "Would refresh" if args.dry_run else "Refreshed"
    logger.info(
        "{} {} ungraded file(s) from courses {} → {}",
        action,
        count,
        ",".join(str(c) for c in settings.course_ids),
        settings.output_dir.resolve(),
    )


def _cmd_grade(args: argparse.Namespace) -> int:
    comment = _grade_comment_text(args)
    if args.snapshot_comment and (
        args.score is not None
        or args.save is not None
        or args.notify
        or args.check_comment
        or comment is not None
    ):
        raise SystemExit(
            "--snapshot-comment cannot be combined with --score, --save, "
            "--notify, --check-comment, --comment, or --comment-file"
        )
    if args.check_comment and (
        args.score is not None
        or args.save is not None
        or args.notify
        or args.snapshot_comment
    ):
        raise SystemExit(
            "--check-comment cannot be combined with --score, --save, "
            "--notify, or --snapshot-comment"
        )
    settings = load_settings()
    root = Path(args.output) if args.output else settings.output_dir
    prep = prepare_grade(root, args.submission_id)
    print_prep(prep)
    if args.snapshot_comment:
        result = snapshot_submission_comments(
            settings,
            prep.submission,
            output_dir=root,
        )
        print(f"moodle_comment_status: {result.status}")
        if result.known_ids is not None:
            print(f"moodle_comment_known_ids: {','.join(result.known_ids)}")
        if result.author_userid:
            print(f"moodle_comment_author_userid: {result.author_userid}")
        if result.error:
            print(f"moodle_comment_error: {result.error}")
        return 0 if result.status == "ok" else 1
    if args.save is not None:
        payload = json.loads(Path(args.save).read_text(encoding="utf-8"))
        path = save_grade_result(
            root,
            args.submission_id,
            tasks=list(payload.get("tasks", [])),
            summary=payload.get("summary"),
            score=payload.get("score", args.score),
        )
        logger.info("Saved grade → {}", path)
    scored = False
    if args.score is not None:
        result = submit_assignment_grade(
            settings,
            prep.submission,
            args.score,
            output_dir=root,
            notify_student=args.notify,
        )
        print(f"moodle_grade_status: {result.status}")
        print(f"moodle_grade_posted: {result.posted}")
        if result.value is not None:
            print(f"moodle_grade: {result.value}")
        if result.error:
            print(f"moodle_grade_error: {result.error}")
        if result.status == "ok":
            scored = True
        else:
            # Structured uncertain output already printed; nonzero for callers.
            return 2
    if args.check_comment and comment is None:
        raise SystemExit("--check-comment requires --comment or --comment-file")
    if comment is not None:
        if args.check_comment:
            known_ids = _parse_known_comment_ids(args.known_comment_ids)
            author = (args.comment_author_userid or "").strip()
            if args.known_comment_ids is None or not author:
                raise SystemExit(
                    "--check-comment requires --known-comment-ids and "
                    "--comment-author-userid from the uncertain POST receipt"
                )
            result = find_submission_comment(
                settings,
                prep.submission,
                comment,
                output_dir=root,
                known_ids=known_ids,
                author_userid=author,
            )
        else:
            result = post_submission_comment(
                settings,
                prep.submission,
                comment,
                output_dir=root,
            )
        print(f"moodle_comment_status: {result.status}")
        print(f"moodle_comment_posted: {result.posted}")
        if result.id is not None:
            print(f"moodle_comment_id: {result.id}")
        if result.known_ids is not None:
            print(f"moodle_comment_known_ids: {','.join(result.known_ids)}")
        if result.author_userid:
            print(f"moodle_comment_author_userid: {result.author_userid}")
        if result.error:
            print(f"moodle_comment_error: {result.error}")
        if result.status == "uncertain":
            return 2
        if result.status == "fail":
            # Pre-POST snapshot (or other non-ambiguous) failure — retry post.
            return 1
        if args.check_comment and result.status == "missing":
            return 1
    if (
        scored
        and not args.keep_local
        and purge_local_submission(root, args.submission_id)
    ):
        print(f"local_purged: {args.submission_id}")
    return 0


def _parse_known_comment_ids(raw: str | None) -> tuple[str, ...]:
    if raw is None:
        return ()
    text = raw.strip()
    if not text:
        return ()
    return tuple(part.strip() for part in text.split(",") if part.strip())


def _grade_comment_text(args: argparse.Namespace) -> str | None:
    if args.comment is not None and args.comment_file is not None:
        raise SystemExit("Use only one of --comment / --comment-file")
    if args.comment_file is not None:
        return args.comment_file.read_text(encoding="utf-8")
    if args.comment is not None:
        return args.comment
    return None


def _cmd_schedule_parse(args: argparse.Namespace) -> int:
    path = write_parsed_schedule(args.schedule_dir, html_path=args.html)
    parsed = load_parsed_schedule(args.schedule_dir)
    print(f"wrote:    {path}")
    print(f"teacher:  {parsed.teacher}")
    print(f"entries:  {len(parsed.entries)}")
    print(f"subjects: {', '.join(f'{k}={v}' for k, v in parsed.subjects.items())}")
    return 0


def _cmd_lab_plan(args: argparse.Namespace) -> None:
    day = args.date or datetime.now(ZoneInfo("Europe/Kyiv")).date()
    schedule = load_parsed_schedule(args.schedule_dir)
    if args.moodle or args.apply:
        settings = load_settings()
        with MoodleClient(settings.base_url, settings.session) as client:
            plan = plan_activities(client, settings.course_ids, schedule, day)
            print(
                json.dumps(
                    [asdict(target) for target in plan], ensure_ascii=False, indent=2
                ),
                flush=True,
            )
            if args.apply:
                apply_activities(client, plan)
        return
    print(
        json.dumps(
            [asdict(lab) for lab in scheduled_labs(schedule, day)],
            ensure_ascii=False,
            indent=2,
        )
    )


def _cmd_grade_status(args: argparse.Namespace) -> int:
    settings = load_settings()
    root = Path(args.output) if args.output else settings.output_dir
    rec = get_submission(root, args.submission_id)
    if rec is None:
        logger.error("Unknown submission id: {}", args.submission_id)
        return 1
    status = check_grade_status(settings, rec, output_dir=root)
    if args.json:
        print(json.dumps(grade_status_as_dict(status), ensure_ascii=False, indent=2))
    else:
        print(f"submission_id: {status.submission_id}")
        print(f"student:       {status.student_name}")
        print(f"lab:           {status.lab_title} ({status.group})")
        print(f"graded:        {str(status.graded).lower()}")
        print(f"needs_grading: {str(status.needs_grading).lower()}")
        print(f"resubmitted:   {str(status.resubmitted).lower()}")
        print(f"grade:         {status.grade if status.grade is not None else ''}")
        print(
            "live_moodle_file_ids: "
            + (
                ",".join(status.live_moodle_file_ids)
                if status.live_moodle_file_ids
                else ""
            )
        )
    # Exit 0 always for interactive use; scripts should read needs_grading
    return 0


def _cmd_submission_identity(args: argparse.Namespace) -> int:
    settings = load_settings()
    root = Path(args.output) if args.output else settings.output_dir
    rec = get_submission(root, args.submission_id)
    if rec is None:
        logger.error("Unknown submission id: {}", args.submission_id)
        return 1
    result = verify_submission_identity(
        settings,
        rec,
        expected_sha256=args.sha256,
        output_dir=root,
    )
    if args.json:
        print(
            json.dumps(
                submission_identity_as_dict(result), ensure_ascii=False, indent=2
            )
        )
    else:
        print(f"submission_id: {args.submission_id}")
        print(f"verdict:       {result.verdict}")
        print(f"matched:       {str(result.matched).lower()}")
        print(f"expected_sha256: {result.expected_sha256}")
        print(
            "live_sha256s:  "
            + (",".join(result.live_sha256s) if result.live_sha256s else "")
        )
        print(
            "live_moodle_file_ids: "
            + (
                ",".join(result.live_moodle_file_ids)
                if result.live_moodle_file_ids
                else ""
            )
        )
        print(f"source:        {result.source}")
        if result.error:
            print(f"error:         {result.error}")
    if result.verdict == "matched":
        return 0
    if result.verdict == "mismatch":
        return 1
    return 2


def _cmd_grade_cap(args: argparse.Namespace) -> int:
    if args.held and args.submitted:
        cap = compute_grade_cap(args.held, args.submitted)
    elif args.submission_id:
        settings = load_settings()
        root = Path(args.output) if args.output else settings.output_dir
        rec = get_submission(root, args.submission_id)
        if rec is None:
            logger.error("Unknown submission id: {}", args.submission_id)
            return 1
        cap = grade_cap_for_submission(
            settings,
            rec,
            subject=args.subject,
            lab_number=args.lab,
            output_dir=root,
        )
    else:
        raise SystemExit("Pass submission_id, or both --held and --submitted")

    payload = grade_cap_as_dict(cap)
    if args.score is not None:
        payload["task_score"] = args.score
        payload["final_score"] = apply_grade_cap(args.score, cap)
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"held_on:      {cap.held_on}")
        print(f"submitted_on: {cap.submitted_on}")
        print(f"submitted_source: {cap.submitted_source}")
        print(f"days_after:   {cap.days_after}")
        print(f"band:         {cap.band}")
        print(f"max_grade:    {cap.max_grade}")
        if args.score is not None:
            print(f"task_score:   {args.score}")
            print(f"final_score:  {payload['final_score']}")
    return 0


def _cmd_held_date(args: argparse.Namespace) -> int:
    subject = args.subject
    lab_number = args.lab
    group = args.group
    if args.submission_id:
        settings = load_settings()
        root = Path(args.output) if args.output else settings.output_dir
        rec = get_submission(root, args.submission_id)
        if rec is None:
            logger.error("Unknown submission id: {}", args.submission_id)
            return 1
        group = group or rec.group
        if lab_number is None:
            lab_number = lab_number_from_title(rec.lab_title)
            if lab_number is None:
                raise SystemExit(
                    f"Could not parse lab number from title {rec.lab_title!r}; pass --lab"
                )
    if not group or lab_number is None:
        raise SystemExit("Need --group and --lab, or a submission_id")

    path = held_path(subject, lab_number, group)
    reused = path.is_file()
    session = ensure_lab_held_date(subject=subject, lab_number=lab_number, group=group)
    if args.json:
        print(json.dumps(asdict(session), ensure_ascii=False, indent=2))
    else:
        print(f"subject:  {session.subject}")
        print(f"lab:      {lab_number}")
        print(f"group:    {session.group}")
        print(f"held_on:  {session.date} ({session.weekday} {session.time})")
        print(f"cached:   {path} ({'reused' if reused else 'wrote'})")
    return 0


def _cmd_submissions(args: argparse.Namespace) -> int:
    settings = load_settings()
    root = Path(args.output) if args.output else settings.output_dir
    if args.reindex:
        records = reindex_from_disk(root)
        logger.info(
            "Indexed {} submission(s) → {}", len(records), root / "submissions.json"
        )
        if args.submission_id is None and not args.json:
            return 0
    if args.submission_id:
        rec = get_submission(root, args.submission_id)
        if rec is None:
            logger.error("Unknown submission id: {}", args.submission_id)
            return 1
        if args.json:
            print(json.dumps(asdict(rec), ensure_ascii=False, indent=2))
        else:
            print(f"id:       {rec.id}")
            print(f"path:     {rec.path}")
            print(f"student:  {rec.student_name} <{rec.student_email}>")
            print(f"lab:      {rec.lab_title} ({rec.group})")
            print(f"assign:   {rec.assign_id}  course={rec.course_id}")
            print(f"moodle:   user={rec.moodle_user_id} file={rec.moodle_file_id}")
        return 0

    records = load_index(root)
    if args.json:
        print(
            json.dumps(
                [asdict(records[k]) for k in sorted(records)],
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        if not records:
            logger.info("No submissions indexed in {}", root / "submissions.json")
            return 0
        for sid in sorted(records):
            rec = records[sid]
            print(f"{rec.id}\t{rec.student_name}\t{rec.group}\t{rec.lab_title}")
        logger.info("{} submission(s) in {}", len(records), root / "submissions.json")
    return 0


if __name__ == "__main__":
    main()
