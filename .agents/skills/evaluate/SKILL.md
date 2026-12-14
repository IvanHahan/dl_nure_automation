---
name: evaluate
description: >-
  Full ХНУРЕ DL grading pipeline by default via workflows/evaluate ICM:
  prepare → judge → publish. Supports scoped /evaluate lab N, group, or
  submission id, plus --review to pause before Moodle. Use when asked to
  run /evaluate or to grade/evaluate/mark any lab submission.
disable-model-invocation: true
---

Follow the [command instructions](command.md).

Treat `$ARGUMENTS` in those instructions as the text supplied after this skill name, or empty if no arguments were supplied.

Procedure lives only in [`workflows/evaluate/`](../../../workflows/evaluate/AGENTS.md) stage contracts.
