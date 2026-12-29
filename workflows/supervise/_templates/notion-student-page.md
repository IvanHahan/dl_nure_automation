# Notion student page (body of a `Студенти КвР` row)

Properties: see `../_shared/systems.md`. Dates = working-day chain from the defence date (`D`).

```
<callout icon="⚠️" color="red_bg">
{blockers: not on schedule / missing files / anything urgent}
</callout>

## Чеклист до захисту <date start="{D}" />

- [ ] Є в графіку захистів — я
- [ ] PDF ПЗ з пошуком — студент, <date start="{D-6}" />
- [ ] Декларація АД (Додаток Ж) — студент, <date start="{D-6}" />
- [ ] Перевірка керівником / нормоконтроль — я, <date start="{D-6}" />
- [ ] Звіт подібності — відповідальна особа кафедри, <date start="{D-5}" />
- [ ] Експертний висновок (Додаток К) — я, <date start="{D-4}" />
- [ ] Відгук (Додаток Д) + підпис у відомості — я, <date start="{D-4}" />
- [ ] Презентація — студент, <date start="{D-3}" />
- [ ] Допуск зав. кафедри — <date start="{D-3}" />
- [ ] ПЗ з КЕП (PAdES) + перевірка czo.gov.ua/verify — <date start="{D-3}" />
- [ ] ПЗ подано в репозиторій ElAr KhNURE — я, <date start="{D-3}" />
- [ ] ПЗ опубліковано в репозиторії (посилання)
- [ ] ПЗ у .docx — студент
- [ ] Рецензія 1 — <date start="{D-2}" />
- [ ] Рецензія 2 — <date start="{D-2}" />
- [ ] Тверда копія секретарю ЕК — студент
- [ ] Усі файли в папці на Диску — я, <date start="{D-1}" />
- [ ] Захист — <date start="{D}" />

## Журнал

- <date start="{YYYY-MM-DD}" /> — {що сталося}. [Лист]({gmail thread url})
```
