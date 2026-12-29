# Systems — accounts, IDs, connector limits

Learned on the first run (2026-12-22). Check here before calling a connector.

## Accounts

| System | Account | Connector |
|---|---|---|
| Google Drive | NURE (university account) | `claude.ai Google Drive e66a11af` — the Personal Drive connector cannot see university folders |
| Gmail | NURE | `claude.ai Gmail 20784b08` |
| Notion | personal workspace ("Ivan Hahanov's Space") | `claude.ai Notion` — one workspace at a time; verify with `notion-get-self` before writing |

## Google Drive

- **Concrete IDs and contacts live in `local/supervise/ids.md` (gitignored). This repo is public — never commit student names, emails or Drive IDs.**
- Year folder (e.g. masters 2026) is owned by the programme; student subfolders are created by the EK secretary.
- Student folders are named `<year>_М_<group>_<Surname>_<I>_<I>` and are **staff-only**.
- Useful files in the masters folder: guidelines `2026_МВ_магистр_СКС-2026.docx`,
  АД guidance `+03_11_Рекомендації_перевірки АД_КвР.pdf`, defence schedule `Графік захистів магістрів <group>.docx`.
- Find a student's files: `search_files` with `'<folderId>' in ancestors`.
- **Two tools:** the Drive connector for *search and reading* (`search_files`, `read_file_content`); **rclone for everything that moves bytes** (download, upload, delete, compare). The connector can't upload real files (inline base64 only, file references refused) and silently converts .docx to Google Docs; it can't edit existing files either.
- `read_file_content` returns only the first 80 pages of a PDF — use rclone to get full theses.

## rclone (remote `nure`)

Set up 2026-12-22: `brew install rclone`; `rclone config create nure drive scope=drive` (browser sign-in as the NURE account). Token in `~/.config/rclone/rclone.conf` (chmod 600; revoke at myaccount.google.com → Security → Third-party connections). The setup command prints the token — delete its log. Shared (staff) folders work by ID via `--drive-root-folder-id <id>`, even though they're not in My Drive. Strip the `client_id` NOTICE line from output.

| Need | Command (`R="--drive-root-folder-id <folder-id>"`) |
|---|---|
| list a student folder (sizes, times, IDs) | `rclone lsjson nure: $R` |
| upload staged files | stage with official names in `local/supervise/<year>/<student>/upload-drive/` (or `outputs/`), then `rclone copy <dir> nure: $R [--include "*.pdf"]` |
| verify an upload | `rclone check <dir> nure: $R --one-way` → "0 differences" |
| download files (incl. ones I edited) | `rclone copy nure: /tmp/x $R --include "<pattern>"` |
| fetch one file by ID (e.g. defence schedule) | `rclone backend copyid nure: <file-id> /tmp/x/` |
| did I change a draft? | download, then `cmp` against the local original; diff text with python-docx |
| remove a draft | `rclone deletefile "nure:<name>" $R --drive-use-trash` (Drive trash, 30 days) |

- A Google Doc and a .docx with the same name collide in rclone (Docs are listed as `.docx`) — trash the Doc first.
- Shared client_id is rate-limited from April 2027 → create an own OAuth client_id before then (rclone.org/drive/#making-your-own-client-id) and re-run `rclone config`.
- Fallback if rclone is broken: open Finder on the staged folder + the Drive folder in the browser; I drag the files.
- Edits to existing Drive files (defence schedule etc.) are still done by me in the browser.

## Repository (openarchive.nure.ua, DSpace)

- Sign in with Google using the **NURE** account. Master's collection: «Кваліфікаційні роботи магістрів (Маг_АПОТ)», handle `document/9326`, UUID `4a6f937d-2b6c-4685-89b3-3e1112f57071`.
- No connector and no API token; use Orca's embedded browser (`orca browser …`, always with `--page <id>`). Don't drive my Chrome window: I may be using it, and background keys are refused there.
- Before starting, check «Your submissions» for a draft and search the collection for a duplicate.
- `/submit?collection=<UUID>` creates a draft at `/workspaceitems/<n>/edit`. Fill it with `browser fill`, attach with `browser upload --selector "input[type=file]"`.
- Quirks: the «Тип» list loads more options as it scrolls («Інше» is near the end); the first «Add more» click for keywords may only refresh the section, so re-snapshot and click again.
- Verify before submitting: reload the draft, re-read every field, compare the page's MD5 with the local PDF.
- «Save for later» keeps a draft, «Discard» deletes it, «Deposit» submits. Stop before the license checkbox and «Deposit» until I say yes.
- Status is under My cabinet → Your submissions: `Workflow` = waiting for the administrator. A rejection comes by email with comments; fix and resubmit.

## Gmail

- Label scheme: `КвР/<year>/<Магістри|Бакалаври>/<Surname>` (matches existing `2024-осінь/<course>/<group>` style). Label every thread with the student, including old ones (search by surname / address).
- One thread per student per phase; follow-ups go as replies in that thread.
- **Attachments:** pass by file reference `sha256:<hash>:<path>`; the file **must sit in this session's scratch dir** (`$ORCA_CHAT_SCRATCH_DIR`). `~/Downloads` and `/tmp` are rejected.
- **Reply with attachment:** use `replyToMessageId` + explicit `to`; do **not** set `replyThreadId` (rejected with attachments).
- Gmail filters can't be created via the connector — label new threads manually or ask me to add a filter.

## Notion

- Hub: "КвР — наукове керівництво" (private, under "ХНУРЕ" in the personal workspace).
- Database `Студенти КвР` (data source ID in `local/supervise/ids.md`).
  Properties: Студент (title), Рівень, Рік захисту, Група, Тема, Дата захисту, Етап, Email, Папка Drive, Мітка Gmail, Наступний крок.
- `Етап` values: Тема й завдання → Чернетки → Нормоконтроль → Перевірка АД → Допуск і КЕП → Рецензії → Захищено.
- Student page body = checklist + журнал (see `_templates/notion-student-page.md`).
- If IDs above stop resolving, the connector is on a different workspace — stop and ask, don't recreate silently.
