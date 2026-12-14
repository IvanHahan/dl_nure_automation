# Factory reference (every evaluate run)

Do not copy these into run records — link and load only what the stage needs.

| Resource | Path | Use |
|---|---|---|
| Subject rubrics | `guidelines/<subject>/labs/lab-N/guidelines.md` | Task verdicts and base score |
| Shared ТПКС deductions | `guidelines/tpks/README.md` | Minor/significant vs INCORRECT |
| Lateness bands | `guidelines/README.md` (lateness cap) + `python -m nure_dl grade-cap` | Clamp before Moodle |
| CLI | `.venv/bin/python -m nure_dl …` from repo root | status, held-date, grade (`ok`/`uncertain` exit 2), cap, comment (`--snapshot-comment`, `--check-comment`, post), `submission-identity` (`matched`/`mismatch`/`inconclusive`) |
| Atomic receipts | `nure_dl.atomic_json.write_json_atomic` | Every `publish.json` update (temp + `os.replace`) |
| Schedule | `local/schedule/parsed.json` | On-schedule groups only |

## Subjects

| Slug | Subject |
|---|---|
| `tpks` | Технології проектування комп'ютерних систем |
