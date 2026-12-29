"""Load one year's plan data, compute its hours and report everything that is not settled.

Usage: python plan.py plan.toml     (exit code 1 when the plan is not ready to build)
"""

from __future__ import annotations

import math
import re
import sys
import tomllib
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

NORMS_PATH = Path(__file__).resolve().parent.parent / "_shared" / "norms.toml"
SECTIONS = {"3": "methodical", "4": "scientific", "5": "organisational"}
SEMESTERS = ("autumn", "spring")
LOAD_COLUMNS = 12
EVIDENCE = re.compile(r"^(record|confirmed): *\S")


def fmt(hours: float) -> str:
    """Format hours the way the form does: comma decimals, no trailing zeros."""
    return f"{hours:.2f}".rstrip("0").rstrip(".").replace(".", ",")


@dataclass(frozen=True)
class Part:
    """One calculated line of an item: quantity x rate, shared between co-authors."""

    norm: str
    units: float
    rate: float
    authors: int = 1
    what: str = ""

    @property
    def hours(self) -> float:
        if self.authors > 1:
            # An equal share of each work, rounded down so that it is never overstated.
            return self.units * math.floor(self.rate / self.authors)
        return round(self.units * self.rate, 2)

    @property
    def formula(self) -> str:
        shared = f" / {self.authors} співавт." if self.authors > 1 else ""
        if self.units == 1 and not shared:
            return f"{fmt(self.hours)}\xa0г"
        return f"{fmt(self.units)} х {fmt(self.rate)}\xa0г{shared} = {fmt(self.hours)}\xa0г"


@dataclass(frozen=True)
class Item:
    """A methodical, scientific or organisational line of the plan."""

    semester: str
    text: str
    result: str
    due: date
    evidence: str
    done: bool
    parts: tuple[Part, ...]

    @property
    def hours(self) -> float:
        return round(sum(p.hours for p in self.parts), 2)

    @property
    def point(self) -> str:
        return ".".join(self.parts[0].norm.split(".")[:2])

    @property
    def section(self) -> str:
        return SECTIONS.get(self.point[0], "")

    @property
    def confirmed(self) -> bool:
        return bool(EVIDENCE.match(self.evidence))

    def completed(self, today: date) -> bool:
        return self.done and self.confirmed and self.due <= today

    @property
    def description(self) -> str:
        if len(self.parts) == 1 and not self.parts[0].what:
            part = self.parts[0]
            # A plain "40 г" would only repeat the result column.
            plain = part.units == 1 and part.authors == 1
            return self.text if plain else f"{self.text}: {part.formula}"
        lines = [f"{p.what}: {p.formula}" for p in self.parts]
        return f"{self.text}:\n" + ";\n".join(lines)


@dataclass(frozen=True)
class Load:
    """A row of the approved teaching load."""

    semester: str
    discipline: str
    groups: str
    students: int
    control: str
    hours: tuple[float, ...]
    done: bool

    @property
    def total(self) -> float:
        return sum(self.hours)


@dataclass
class Plan:
    """A year's plan with its derived totals."""

    head: dict[str, Any]
    load: list[Load]
    items: list[Item]
    duties: list[str]
    changes: list[dict[str, str]]
    conclusions: list[dict[str, str]]
    norms: dict[str, Any] = field(repr=False)

    @property
    def target(self) -> float:
        return round(self.head["annual_norm"] * self.head["rate"], 2)

    def section(self, name: str, semester: str | None = None) -> list[Item]:
        return [i for i in self.items if i.section == name and semester in (None, i.semester)]

    def teaching(self, semester: str | None = None) -> float:
        return sum(r.total for r in self.load if semester in (None, r.semester))

    def hours(self, name: str) -> float:
        if name == "teaching":
            return self.teaching()
        return round(sum(i.hours for i in self.section(name)), 2)

    @property
    def total(self) -> float:
        names = ("teaching", *SECTIONS.values())
        return round(sum(self.hours(n) for n in names), 2)

    def minimum(self, name: str) -> float:
        return self.norms["minimums"][self.head["position"]][name] * self.head["rate"]

    def unfinished_count(self, today: date, semester: str | None = None) -> int:
        return sum(
            not item.completed(today) for item in self.items if semester in (None, item.semester)
        ) + sum(not row.done for row in self.load if semester in (None, row.semester))


def load_plan(path: Path, norms_path: Path = NORMS_PATH) -> Plan:
    """Read a plan data file. Missing required keys raise KeyError."""
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    norms = tomllib.loads(norms_path.read_text(encoding="utf-8"))
    for item in raw.get("item", []):
        if not item["parts"]:
            raise ValueError(f"item needs at least one part: {item['text']}")
    items = [
        Item(
            semester=i["semester"],
            text=i["text"],
            result=i["result"],
            due=i["due"],
            evidence=i.get("evidence", ""),
            done=i.get("done", False),
            parts=tuple(Part(**p) for p in i["parts"]),
        )
        for i in raw.get("item", [])
    ]
    rows = [
        Load(**{**r, "hours": tuple(r["hours"]), "done": r.get("done", False)})
        for r in raw.get("load", [])
    ]
    return Plan(
        head=raw["plan"],
        load=rows,
        items=items,
        duties=raw.get("duties", []),
        changes=raw.get("change", []),
        conclusions=raw.get("conclusion", []),
        norms=norms,
    )


def _check_item(item: Item, norms: dict[str, Any], today: date) -> list[str]:
    name = item.text[:70]
    found: list[str] = []
    if not item.confirmed:
        found.append(f"unconfirmed: {name} ({fmt(item.hours)} г)")
    if item.semester not in SEMESTERS:
        found.append(f"unknown semester {item.semester!r}: {name}")
    if item.done and item.due > today:
        found.append(f"marked done before its due date {item.due}: {name}")
    if len({".".join(p.norm.split(".")[:2]) for p in item.parts}) != 1:
        found.append(f"parts belong to different norm points: {name}")
    for p in item.parts:
        norm = norms["norms"].get(p.norm)
        if norm is None:
            found.append(f"norm {p.norm} is not in norms.toml: {name}")
        elif p.rate > norm["max"]:
            found.append(f"rate {fmt(p.rate)} exceeds norm {p.norm} ({fmt(norm['max'])}): {name}")
        elif norm.get("exact") and p.rate != norm["max"]:
            found.append(f"norm {p.norm} is fixed at {fmt(norm['max'])}, got {fmt(p.rate)}: {name}")
        elif norm["max"] >= 1 and p.rate != int(p.rate):
            found.append(f"rate {fmt(p.rate)} looks like a balancing figure: {name}")
        if p.units <= 0 or p.rate <= 0 or p.authors < 1:
            found.append(f"units, rate and authors must be positive: {name}")
    return found


def problems(plan: Plan, today: date | None = None) -> list[str]:
    """Everything that must be settled before the plan can be built as final."""
    today = today or date.today()
    found: list[str] = []
    for key in ("year_source", "norm_source", "load_source"):
        if not plan.head.get(key):
            found.append(f"plan.{key} is empty")
    if not plan.load:
        found.append("no teaching load")
    for row in plan.load:
        if len(row.hours) != LOAD_COLUMNS:
            found.append(f"load row needs {LOAD_COLUMNS} hour columns: {row.discipline}")
        if row.semester not in SEMESTERS:
            found.append(f"unknown semester {row.semester!r}: {row.discipline}")
    if round(plan.teaching(), 2) != round(plan.head["load_total"], 2):
        found.append(
            f"load rows sum to {fmt(plan.teaching())}, sheet says {fmt(plan.head['load_total'])}"
        )
    for item in plan.items:
        found += _check_item(item, plan.norms, today)

    yearly: dict[str, float] = {}
    for part in (p for i in plan.items for p in i.parts):
        if plan.norms["norms"].get(part.norm, {}).get("yearly"):
            yearly[part.norm] = yearly.get(part.norm, 0) + part.hours
    for key, used in yearly.items():
        limit = plan.norms["norms"][key]["max"]
        if used > limit:
            found.append(f"norm {key} allows {fmt(limit)} г a year, plan has {fmt(used)}")

    if plan.head["position"] not in plan.norms["minimums"]:
        found.append(f"no minimums for position {plan.head['position']!r}")
    else:
        for name in ("teaching", *SECTIONS.values()):
            have, need = plan.hours(name), plan.minimum(name)
            if have < need:
                found.append(f"{name}: {fmt(have)} г is below the minimum {fmt(need)}")
    gap = round(plan.target - plan.total, 2)
    if gap > 0:
        found.append(f"shortfall: {fmt(gap)} г ({fmt(plan.total)} of {fmt(plan.target)})")

    for c in plan.conclusions:
        semester = c["semester"]
        unfinished = plan.unfinished_count(today, semester)
        if unfinished:
            found.append(f"conclusion for {semester}, but {unfinished} entries are not done")
    return found


def summary(plan: Plan) -> str:
    """A short hours table for the terminal."""
    lines = [f"{plan.head['year']}  {plan.head['position']} {fmt(plan.head['rate'])}"]
    known = plan.head["position"] in plan.norms["minimums"]
    for name in ("teaching", *SECTIONS.values()):
        least = f"  (min {fmt(plan.minimum(name))})" if known else ""
        lines.append(f"  {name:<15}{fmt(plan.hours(name)):>8}{least}")
    lines.append(f"  {'total':<15}{fmt(plan.total):>8}  of {fmt(plan.target)}")
    if plan.total > plan.target:
        lines.append(f"  over the norm by {fmt(plan.total - plan.target)} г")
    return "\n".join(lines)


def main() -> int:
    try:
        plan = load_plan(Path(sys.argv[1]))
    except ValueError as exc:
        print(f"Invalid plan: {exc}", file=sys.stderr)
        return 1
    print(summary(plan))
    found = problems(plan)
    print("\nReady to build." if not found else f"\nNot ready, {len(found)} to settle:")
    for line in found:
        print(f"  - {line}")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
