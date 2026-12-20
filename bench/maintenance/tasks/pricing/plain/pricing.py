"""Cart pricing in cents. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Line:
    unit_cents: int
    qty: int


def total(lines: list[Line], code: str) -> int | str:
    if any(line.unit_cents < 0 or line.qty <= 0 for line in lines):
        return "err:line"
    if code not in ("", "TEN"):
        return "err:code"
    subtotal = sum(line.unit_cents * line.qty for line in lines)
    discount = subtotal * 10 // 100 if code == "TEN" else 0
    return subtotal - discount
