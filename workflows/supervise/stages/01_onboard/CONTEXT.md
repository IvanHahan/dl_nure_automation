# 01_onboard — Set a student up in every system

One job: make the student exist consistently in Drive, Gmail, Notion and `local/`, and send the kickoff email.

## Inputs

- Working: student surname (and year/level if ambiguous)
- Reference: `../../_shared/systems.md`, `../../_shared/regulations.md`
- Reference: `../../_templates/email-kickoff.md`, `../../_templates/notion-student-page.md`, `../../_templates/status.md`

## Process

1. **Drive.** In the year's folder, find `<year>_<level>_<group>_<Surname>_*`. Record folder ID, group, initials. List its contents (`'<id>' in ancestors`). Check permissions: if the student isn't on it, they email files to me.
2. **Schedule.** Read the defence schedule doc (`rclone backend copyid nure: <schedule-id> /tmp/x/`, then read the table rows). Record date/slot. If the student is missing → flag to me (I edit the schedule in the browser; the connector can't).
3. **Email address + history.** Search NURE Gmail by surname. Record address; collect existing threads (topic agreement, etc.).
4. **Gmail label.** Create `КвР/<year>/<level>/<Surname>` if missing; apply to every thread found.
5. **Notion.** `notion-get-self` → confirm personal workspace. Add a row to `Студенти КвР` with all properties; body from `notion-student-page.md`, checklist dates computed from the defence date (working days). Mark the topic as a working title until checked against the order (наказ).
6. **Local.** Create `local/supervise/<year>/<slug>/status.md` from the template (slug = `surname-i-i`, latin).
7. **Kickoff email.** Draft from `email-kickoff.md` (Ukrainian, formal «Ви»): required documents grouped by who produces them, deadlines, "send files to me by email". Attach the guidelines (copy into the scratch dir first). Show me → send on approval → log in Notion журнал.

**Early-stage student** (topic still forming, no Drive folder, defence a year out): do steps 3–6 only. Leave `Дата захисту` empty and the Drive folder blank, set `Рік захисту` from the group (СКСм-YY-1 → defends Dec YY+1), `Етап` = «Тема й завдання», and fill the журнал from the topic threads. No kickoff email. Run steps 1, 2 and 7 when the year's Drive folder and schedule appear.

## Outputs

- Gmail label with threads; Notion row + page; `status.md`; sent kickoff (thread ID in Notion журнал)

## Check

- [ ] Drive folder ID, group, defence date recorded in Notion
- [ ] Student is on the defence schedule (or flagged to me)
- [ ] Label exists and is applied to all the student's threads
- [ ] Notion checklist dates fall on working days
- [ ] Kickoff email approved by me before sending
