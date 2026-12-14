# Lab 5 — evaluation guidelines

Subject: **Технології проектування комп'ютерних систем** (ТПКС).

Лабораторна робота 5: **Асерції** (SystemVerilog assertions). Use the student's assigned variant to identify the required sequence and assertion formulations.

## Task 1 — sequence with direct and parallel assertions

- Locate the variant formulation for the sequence and for the assertions that must cover it.
- Find the SystemVerilog `sequence` in the submission and check that it matches the variant (events, timing, and boolean conditions).
- Check that the submission implements both a **direct** assertion and a **parallel** assertion for that sequence, each matching the variant formulation.
- Mark Task 1 **INCORRECT** when the sequence or a required assertion style is missing, or when the implementation does not match the variant. Classify localized issues with the [shared ТПКС grading deductions](../../README.md#grading-deductions).

## Task 2 — assertions on the Lab 3 state machine

- Locate the Lab 3 Moore/Mealy state machine reused in this lab (or an equivalent copy in the Lab 5 materials).
- Check that the submission implements **two direct** and **two parallel** assertions on that machine.
- Verify that each assertion relates to the FSM behavior (states, transitions, or outputs) rather than being an unrelated placeholder.
- Mark Task 2 **INCORRECT** when required assertion counts or styles are missing. Apply the shared deductions to localized issues in an otherwise complete set.

## Grading

| Tasks meeting core requirements | Base score |
|---------------------------------|-----------:|
| Both tasks | 100 |
| Either task | 70 |
| Neither task | 0 |

Subtract **5 points per minor issue** and **10 points per significant issue** on tasks that count toward the base score. Apply the lateness cap after deductions with `python -m nure_dl grade-cap`. Leave Moodle feedback naming the affected sequence or assertion and explaining the deduction or incorrect verdict.
