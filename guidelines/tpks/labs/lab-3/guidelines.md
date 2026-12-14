# Lab 3 — evaluation guidelines

Subject: **Технології проектування комп'ютерних систем** (ТПКС).

Лабораторна робота 3: **Розробка автоматів Мура та Мілі** (Moore and Mealy machines).

## Task 1 — finite-state machine

The submission must include a state diagram and two implementations of the machine shown in the diagram, one in Verilog and one in SystemVerilog.

Check the initial state, transition conditions, and output behavior in both implementations, including whether outputs depend on the state alone (Moore) or on the state and inputs (Mealy). Missing required artifacts or a failure to implement the core FSM behavior makes Task 1 **INCORRECT**. Classify localized issues using the [shared ТПКС grading deductions](../../README.md#grading-deductions).

## Task 2 — SystemVerilog interface and test program

Check the following Task 2 requirements:

- The SystemVerilog interface is implemented correctly and connects the right inputs and outputs to the machine from Task 1.
- The test program uses that interface to drive and observe the machine.
- The program generates test inputs via `randomize()` or `$urandom` / `urandom` (Riviera Pro may block `randomize()`).

Mark Task 2 **INCORRECT** when a core component or required behavior is missing. Apply the shared deductions to localized issues in a verifiable implementation.

## Grading

| Tasks meeting core requirements | Base score |
|---------------|-----------:|
| Task 1 and Task 2 | 100 |
| Task 1 only | 70 |
| Task 1 incomplete or incorrect | 0 |

Count tasks with deductions toward the base score. Subtract the shared deductions first, then apply the subject-wide lateness cap using `python -m nure_dl grade-cap`. Leave a Moodle submission comment for each deducted or incorrect task.
