# ТПКС — Технології проектування комп'ютерних систем

Evaluation guidelines for this subject. Each lab is a folder:

```
labs/lab-N/
  guidelines.md     # how to judge + grading scale
  held/<group>.json # local cache only (gitignored) — from held-date
```

| Folder | Lab |
|--------|-----|
| `labs/lab-1/` | Лабораторна робота 1 |
| `labs/lab-2/` | Лабораторна робота 2 — поведінкові/структурні SV-моделі |
| [labs/lab-3/](labs/lab-3/guidelines.md) | Лабораторна робота 3 — автомати Мура та Мілі |
| [labs/lab-4/](labs/lab-4/guidelines.md) | Лабораторна робота 4 — ALU та клас транзакцій |
| [labs/lab-5/](labs/lab-5/guidelines.md) | Лабораторна робота 5 — асерції |

Schedule: put the I@S HTML in `local/schedule/`, then `python -m nure_dl schedule-parse` → `local/schedule/parsed.json`.
Held-on: `python -m nure_dl held-date` (Lab N = N-th `ТПКС Лб` for the group). Reuse `held/*.json` if present.

## Grading deductions

Assess each task against its lab requirements before calculating the grade.

| Finding | How to score it |
|---------|-----------------|
| Minor issue | Count the task toward the lab's base score and deduct **5 points**. Examples include an isolated timing annotation or a small testbench omission that leaves the required behavior verifiable. |
| Significant issue | Count the task toward the base score and deduct **10 points**. Examples include an isolated incorrect reset polarity or a faulty secondary mode when the main circuit or state machine is implemented and verifiable. |
| Core requirement fails | Mark the task **INCORRECT** and use the lab's base-score table. Examples include a missing required diagram or implementation, or a model that fails to implement the main circuit or FSM behavior. |

Deduct once per distinct issue on tasks that count toward the base score. Apply the [lateness cap](../README.md#lateness-cap-all-subjects) after deductions. For example, a base score of 100 with a 5-point issue and a 10-point issue becomes 85, then becomes 80 if the lateness cap is 80.

Leave a Moodle comment identifying the affected task, the specific issue, and the deduction or reason the task was marked incorrect.
