# Lab 4 — evaluation guidelines

Subject **Технології проектування комп'ютерних систем** (ТПКС).

Лабораторна робота 4 covers a SystemVerilog ALU and a transaction class with operation-specific constraints. Use the student's assigned variant to identify the required operations and five constraints.

## Task 1 — ALU operations

- Compare the supported operation list in the variant with the ALU implementation. Check every required opcode and confirm it selects the correct operation.
- Check operand handling and the result against the variant. Pay particular attention to operand order, signedness, bit width, and shift behavior where relevant.
- Record any missing operation or behavior mismatch by opcode. Use the [shared ТПКС grading deductions](../../README.md#grading-deductions) to distinguish localized defects from an implementation that fails the task's core requirements.

## Task 2 — transaction class constraints

- Locate the transaction class and the randomized operation and operand fields used by the constraints.
- Match each of the five required constraints to the class code. Verify that each rule applies to the intended operation and restricts the intended fields to the required values or ranges.
- Check that the five rules work together. Each required operation must still have legal transactions, and constraints for one operation must leave unrelated operations governed by their own rules.
- Record each missing or faulty rule by operation. Count the five required rules individually, even when several appear in one SystemVerilog constraint block. Apply the shared deductions to localized issues when the core constraint logic is present and verifiable.

## Grading

| Tasks meeting core requirements | Base score |
|---------------------------------|-----------:|
| Both tasks | 100 |
| Either task | 70 |
| Neither task | 0 |

Subtract **5 points per minor issue** and **10 points per significant issue** on tasks that count toward the base score. Apply the lateness cap after deductions with `python -m nure_dl grade-cap`. Leave Moodle feedback naming any affected opcode or constraint and explaining the deduction or incorrect verdict.
