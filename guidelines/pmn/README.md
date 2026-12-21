# ПМН — Прикладне машинне навчання

Evaluation guidelines for this subject. Each lab is a folder:

```
labs/lab-N/
  guidelines.md     # how to judge + grading scale
  held/<group>.json # local cache only (gitignored) — from held-date
```

| Folder | Lab |
|--------|-----|
| [labs/lab-1/](labs/lab-1/guidelines.md) | Лабораторна робота 1 — регресія та класифікація |
| [labs/lab-2/](labs/lab-2/guidelines.md) | Лабораторна робота 2 — навчання без вчителя та нейронні мережі |
| [labs/lab-3/](labs/lab-3/guidelines.md) | Лабораторна робота 3 — детекція об'єктів |
| [labs/lab-4/](labs/lab-4/guidelines.md) | Лабораторна робота 4 — обробка природної мови за допомогою трансформерів |

Schedule: put the I@S HTML in `local/schedule/`, then `python -m nure_dl schedule-parse` → `local/schedule/parsed.json`.
Held-on: `python -m nure_dl held-date` (Lab N = N-th `ПМН Лб` for the group). Reuse `held/*.json` if present.
