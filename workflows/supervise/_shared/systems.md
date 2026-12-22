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
- **Limits:**
  - The connector cannot edit the content of existing files (`update_file` = metadata only). `.docx` in Drive cannot be edited by the Docs connector either (it reads native Google Docs only). → Edits to the defence schedule etc. are done by me in the browser.
  - Uploads (`create_file`) take inline base64 only — file references are refused. It also converts .docx to a Google Doc by default — I want real .docx files in Drive, so upload everything (drafts included) via rclone instead.
  - **Real files go through rclone** (remote `nure`, NURE account, scope `drive`; config `~/.config/rclone/rclone.conf`, mode 600). Stage with official names in `local/supervise/<year>/<student>/upload-drive/`, then:
    `rclone copy upload-drive/ nure: --drive-root-folder-id <folder-id>` and verify with `rclone check upload-drive/ nure: --drive-root-folder-id <folder-id> --one-way`.
    Shared folders work by ID even though they're not in My Drive. rclone's shared client_id gets rate-limited from April 2027 — make an own client_id before then (rclone.org/drive/#making-your-own-client-id). If rclone breaks: drag the staged files in the browser.
  - It can create new files and add to folders where `canAddChildren=true` (student folders).
  - `read_file_content` returns only the first 80 pages of a PDF — use `download_file_content` for full theses.

## Gmail

- Label scheme: `КвР/<year>/<Магістри|Бакалаври>/<Surname>` (matches existing `2024-осінь/<course>/<group>` style). Label every thread with the student, including old ones (search by surname / address).
- One thread per student per phase; follow-ups go as replies in that thread.
- **Attachments:** pass by file reference `sha256:<hash>:<path>`; the file **must sit in this session's scratch dir** (`$ORCA_CHAT_SCRATCH_DIR`). `~/Downloads` and `/tmp` are rejected.
- **Reply with attachment:** use `replyToMessageId` + explicit `to`; do **not** set `replyThreadId` (rejected with attachments).
- Gmail filters can't be created via the connector — label new threads manually or ask me to add a filter.

## Notion

- Hub: "КвР — наукове керівництво" (private, workspace top level).
- Database `Студенти КвР` (data source ID in `local/supervise/ids.md`).
  Properties: Студент (title), Рівень, Рік захисту, Група, Тема, Дата захисту, Етап, Email, Папка Drive, Мітка Gmail, Наступний крок.
- `Етап` values: Тема й завдання → Чернетки → Нормоконтроль → Перевірка АД → Допуск і КЕП → Рецензії → Захищено.
- Student page body = checklist + журнал (see `_templates/notion-student-page.md`).
- If IDs above stop resolving, the connector is on a different workspace — stop and ask, don't recreate silently.
