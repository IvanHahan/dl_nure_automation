# Email — send ПЗ to the department АД checker

Used in 02_track once the student's ПЗ PDF has arrived. Checker's address lives in `local/supervise/ids.md` (Department contacts).

**Attachment:** the **full** ПЗ PDF, title page to the last appendix, searchable, official file name `<year>_М_АПОТ_<group>_<Surname>_<I>_<B>.pdf`. Do NOT trim: the university АД recommendations (Nov 2026, «Рекомендації перевірки АД КвР») override МВ §5.12, which says to drop title pages/references/appendices.

**Subject:** Перевірка на АД: КвР {рівня} {Прізвище І.Б.} ({група}), захист {DD.MM}

```
Добрий день, {Ім'я По батькові}!

Надсилаю на перевірку на академічну доброчесність кваліфікаційну роботу {магістра|бакалавра}, науковим керівником якої я є:

- Здобувач: {ПІБ повністю}, гр. {група}
- Тема: «{тема за наказом}»
- Захист: {DD.MM.YYYY}

У вкладенні — повний текст кваліфікаційної роботи (від титульного аркуша до останньої сторінки додатків, PDF з пошуком за текстом). {Авторська декларація академічної доброчесності — у вкладенні. | Авторську декларацію академічної доброчесності надішлю окремо, щойно отримаю підписану від студента.}

Буду вдячний за повний звіт подібності — він потрібен мені для експертного висновку (термін — {D-4}).

З повагою,
{підпис}
```

Lesson (first run): the declaration arrived unsigned, so the ПЗ went first with "declaration to follow". Strictly МВ says no check without the declaration — prefer sending both together when time allows.

Lesson (first run, 2): I first sent a trimmed version per МВ §5.12 and had to resend the full one. When МВ and the university recommendations disagree, the university document wins — check it first.
