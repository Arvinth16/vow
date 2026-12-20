"""Cart pricing in cents. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass

from vow.port import contract


@dataclass(frozen=True)
class Line:
    unit_cents: int
    qty: int


@contract(
    ensures=[
        "isinstance(result, str) or 0 <= result <= sum(l.unit_cents * l.qty for l in lines)",
        "isinstance(result, str) or code != '' or result == sum(l.unit_cents * l.qty for l in lines)",
        "isinstance(result, str) or code != 'TEN' or result == sum(l.unit_cents * l.qty for l in lines) "
        "- sum(l.unit_cents * l.qty for l in lines) * 10 // 100",
    ],
    examples=["total([Line(250, 2), Line(99, 1)], '') == 599", "total([Line(999, 1)], 'TEN') == 900",
              "total([Line(1, 1)], 'SAVE') == 'err:code'"])
def total(lines: list[Line], code: str) -> int | str:
    if any(line.unit_cents < 0 or line.qty <= 0 for line in lines):
        return "err:line"
    if code not in ("", "TEN"):
        return "err:code"
    subtotal = sum(line.unit_cents * line.qty for line in lines)
    discount = subtotal * 10 // 100 if code == "TEN" else 0
    return subtotal - discount
