# Lab 1 — evaluation guidelines

Subject: **Технології проектування комп'ютерних систем** (ТПКС).

Лабораторна робота 1: SystemVerilog models of digital devices (gate-level, dataflow, mixed / FSM).

## Tasks (typical)

Identify from the student report (wording varies):

1. **Gate-level** model (+ testbench) for the combinational scheme (variant figure).
2. **Dataflow** model of the same scheme; TB compares dataflow vs gate-level (SEED rules as in the assignment text).
3. **Mixed** model for the sequential / FSM scheme (variant figure) + TB.

## Correctness

- Per task: scheme/FSM diagram **and** implementation code must both be present.
- Missing diagram for that task → **INCORRECT**.
- Missing code for that task → **INCORRECT**.
- If both are present, compare gate types, connectivity, FSM next-state logic, or flip-flop wiring against the diagram. Classify any mismatch using the [shared ТПКС grading deductions](../../README.md#grading-deductions).
- Ignore waveforms, kernel dumps, and EDA Playground links as proof.

## Grading

Base scores before deductions:

- if only 1 is done correctly - 60 grade
- 2 - 70
- 3 - 100

Count tasks that meet core requirements, including tasks with deductions. Apply the shared deductions to the base score. If no task meets core requirements, submit **0** on DL unless the instructor specifies another value.

After the task score, clamp with lateness via `python -m nure_dl grade-cap` (≤2 weeks → max 100; 2–6 weeks → max 90; later → max 80). Submit `final_score`.

## Moodle comment

Leave a Moodle submission comment for each deducted or incorrect task, following the shared guidance.
