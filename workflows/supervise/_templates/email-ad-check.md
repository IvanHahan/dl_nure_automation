# Email — send ПЗ to the department АД checker

Used in 02_track once the student's ПЗ PDF has arrived. Checker's address lives in `local/supervise/ids.md` (Department contacts).

**Attachment:** ПЗ PDF trimmed to реферат → висновки (drop title page, завдання, перелік джерел, додатки — МВ §5.12), keeping the official file name `<year>_М_АПОТ_<group>_<Surname>_<I>_<B>.pdf`. Trim locally (pypdf, pages a–b) into `local/supervise/<year>/<slug>/ad-check/`.

**Subject:** Перевірка на АД: КвР {рівня} {Прізвище І.Б.} ({група}), захист {DD.MM}

```
Добрий день, {Ім'я По батькові}!

Надсилаю на перевірку на академічну доброчесність кваліфікаційну роботу {магістра|бакалавра}, науковим керівником якої я є:

- Здобувач: {ПІБ повністю}, гр. {група}
- Тема: «{тема за наказом}»
- Захист: {DD.MM.YYYY}

У вкладенні — текст пояснювальної записки без титульних аркушів, переліку джерел посилання та додатків (PDF з пошуком за текстом). {Авторська декларація академічної доброчесності — у вкладенні. | Авторську декларацію академічної доброчесності надішлю окремо, щойно отримаю підписану від студента.}

Буду вдячний за повний звіт подібності — він потрібен мені для експертного висновку (термін — {D-4}).

З повагою,
{підпис}
```

Lesson (first run): the declaration arrived unsigned, so the ПЗ went first with "declaration to follow". Strictly МВ says no check without the declaration — prefer sending both together when time allows.
