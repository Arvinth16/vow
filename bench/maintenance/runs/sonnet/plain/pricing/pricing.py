"""Cart pricing in cents. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Line:
    unit_cents: int
    qty: int


DISCOUNT_CAP = 5000
SHIPPING_CENTS = 499
FREE_SHIPPING_FROM = 5000
BULK_MIN_QTY = 10


def total(lines: list[Line], code: str) -> int | str:
    if any(line.unit_cents < 0 or line.qty <= 0 for line in lines):
        return "err:line"
    if code not in ("", "TEN", "BULK"):
        return "err:code"
    if not lines:
        return 0
    subtotal = sum(line.unit_cents * line.qty for line in lines)
    discount = 0
    if code == "TEN":
        discount = subtotal * 10 // 100
    elif code == "BULK":
        # 5% per qualifying line, rounded half up to the cent
        discount = sum(
            (line.unit_cents * line.qty * 5 + 50) // 100
            for line in lines
            if line.qty >= BULK_MIN_QTY
        )
    discount = min(discount, DISCOUNT_CAP, subtotal)
    price = subtotal - discount
    if price < FREE_SHIPPING_FROM:
        price += SHIPPING_CENTS
    return price
