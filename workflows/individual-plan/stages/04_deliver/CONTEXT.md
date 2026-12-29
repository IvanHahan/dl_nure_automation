# 04_deliver — Review and upload

One job: the approved file reaches the department, and nothing of theirs or mine is lost.

## Inputs

- Working: the built `.docx` / `.pdf`; target = that year's subfolder of АПОТ-15 (ID in `local/individual-plan/ids.md`)
- Reference: `../../../supervise/_shared/systems.md` (rclone)

## Process

1. Show me the hours table and the files. Wait for my approval of this version. A draft is uploaded only if I ask for it by name; say what is unconfirmed first.
2. List the folder: `rclone lsjson nure: --drive-root-folder-id <id> --hash`.
3. **Same name already there?** Download it and compare with the last version we uploaded. If it differs, someone edited it: show me the differences and stop.
4. Upload with `rclone copyto … --immutable` (refuses to overwrite). To replace a file whose content is still ours, drop `--immutable` after step 3.
5. List again and compare the md5 with the local file.
6. I sign, then the head signs. Ask the department which format they want if unknown.

## Outputs

- The file in the department folder; its md5 and date noted in `local/individual-plan/<year>/log.md`

## Check

- md5 matches; no other file in the folder changed
