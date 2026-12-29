# AGENTS.md

Use the methodology skill for task lifecycle and PR handoff.

## Stack

Python 3.11+, setuptools, HTTPX, Beautiful Soup, and Loguru.

## Commands

- Create the environment with `python3 -m venv .venv`.
- Install the project with `.venv/bin/python -m pip install -e .`.
- Run the CLI with `.venv/bin/python -m nure_dl`.

## Repo layout

- `src/nure_dl/` contains the CLI and Moodle workflows.
- `guidelines/` contains grading criteria.
- `downloads/` and `local/` hold local student submissions and schedule data.
- `workflows/evaluate/` is the ICM pipeline for `/evaluate` (prepare → judge → publish).
- `workflows/supervise/` is the ICM pipeline for thesis supervision (onboard → track → package → defence).
- `workflows/individual-plan/` is the ICM pipeline for the yearly individual plan (collect → confirm → build → deliver).

## Jira

Not used.

## GitHub Issues

- Use GitHub Issues as the project task list.
- Backlog query: `is:issue is:open assignee:@me`.

## Branching

- Integration branch: `main`
- Release branch: `main`
