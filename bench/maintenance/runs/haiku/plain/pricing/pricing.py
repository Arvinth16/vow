"""Cart pricing in cents. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass

MAX_DISCOUNT_CENTS = 5000
SHIPPING_CENTS = 499
FREE_SHIPPING_FROM_CENTS = 5000


@dataclass(frozen=True)
class Line:
    unit_cents: int
    qty: int


def _bulk_discount(line: Line) -> int:
    """5% off a line with qty >= 10, rounded half up to the cent."""
    if line.qty < 10:
        return 0
    amount = line.unit_cents * line.qty
    return (amount + 10) // 20  # amount * 5% rounded half up, exact in integers


def total(lines: list[Line], code: str) -> int | str:
    if any(line.unit_cents < 0 or line.qty <= 0 for line in lines):
        return "err:line"
    if code not in ("", "TEN", "BULK"):
        return "err:code"
    subtotal = sum(line.unit_cents * line.qty for line in lines)
    if code == "TEN":
        discount = subtotal * 10 // 100
    elif code == "BULK":
        discount = sum(_bulk_discount(line) for line in lines)
    else:
        discount = 0
    discount = min(discount, MAX_DISCOUNT_CENTS, subtotal)
    if not lines:
        return 0  # empty cart: no shipping
    price = subtotal - discount
    shipping = SHIPPING_CENTS if price < FREE_SHIPPING_FROM_CENTS else 0
    return price + shipping
