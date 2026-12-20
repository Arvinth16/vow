"""Cart pricing in cents. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass

from vow.port import contract

VALID_CODES = ("", "TEN", "BULK")
BULK_MIN_QTY = 10
DISCOUNT_CAP = 5000
SHIPPING_FEE = 499
FREE_SHIPPING_FROM = 5000


@dataclass(frozen=True)
class Line:
    unit_cents: int
    qty: int


@contract(
    ensures=["result == sum(l.unit_cents * l.qty for l in lines)"],
    examples=["_subtotal([Line(250, 2), Line(99, 1)]) == 599", "_subtotal([]) == 0"])
def _subtotal(lines: list[Line]) -> int:
    return sum(line.unit_cents * line.qty for line in lines)


@contract(
    ensures=[
        "any(l.unit_cents < 0 or l.qty <= 0 for l in lines) or 0 <= result <= _subtotal(lines)",
        "any(l.unit_cents < 0 or l.qty <= 0 for l in lines) "
        "or result == sum((l.unit_cents * l.qty * 5 + 50) // 100 for l in lines if l.qty >= BULK_MIN_QTY)",
    ],
    examples=["_bulk_discount([Line(1, 9)]) == 0", "_bulk_discount([Line(1, 10)]) == 1",
              "_bulk_discount([Line(1, 50)]) == 3", "_bulk_discount([Line(1, 50), Line(1, 1)]) == 3",
              "_bulk_discount([Line(100, 100)]) == 500", "_bulk_discount([Line(3, 11)]) == 2"])
def _bulk_discount(lines: list[Line]) -> int:
    """5% off each line with qty >= BULK_MIN_QTY, rounded half up to the cent, per line."""
    return sum((line.unit_cents * line.qty * 5 + 50) // 100 for line in lines if line.qty >= BULK_MIN_QTY)


@contract(
    ensures=[
        "any(l.unit_cents < 0 or l.qty <= 0 for l in lines) or 0 <= result <= DISCOUNT_CAP",
        "any(l.unit_cents < 0 or l.qty <= 0 for l in lines) or result <= _subtotal(lines)",
        "any(l.unit_cents < 0 or l.qty <= 0 for l in lines) or code in ('TEN', 'BULK') or result == 0",
        "any(l.unit_cents < 0 or l.qty <= 0 for l in lines) or code != 'TEN' "
        "or result == min(_subtotal(lines) * 10 // 100, DISCOUNT_CAP, _subtotal(lines))",
        "any(l.unit_cents < 0 or l.qty <= 0 for l in lines) or code != 'BULK' "
        "or result == min(_bulk_discount(lines), DISCOUNT_CAP, _subtotal(lines))",
    ],
    examples=["_discount([Line(999, 1)], 'TEN') == 99", "_discount([Line(60000, 1)], 'TEN') == 5000",
              "_discount([Line(2000, 100)], 'BULK') == 5000", "_discount([Line(1, 1)], '') == 0"])
def _discount(lines: list[Line], code: str) -> int:
    subtotal = _subtotal(lines)
    if code == "TEN":
        raw = subtotal * 10 // 100
    elif code == "BULK":
        raw = _bulk_discount(lines)
    else:
        raw = 0
    return min(raw, DISCOUNT_CAP, subtotal)


@contract(
    ensures=[
        "result in (0, SHIPPING_FEE)",
        "result == 0 or (bool(lines) and price < FREE_SHIPPING_FROM)",
        "result == SHIPPING_FEE or not lines or price >= FREE_SHIPPING_FROM",
    ],
    examples=["_shipping([], 0) == 0", "_shipping([Line(1, 1)], 4999) == 499",
              "_shipping([Line(1, 1)], 5000) == 0"])
def _shipping(lines: list[Line], price: int) -> int:
    if not lines or price >= FREE_SHIPPING_FROM:
        return 0
    return SHIPPING_FEE


@contract(
    ensures=[
        "any(l.unit_cents < 0 or l.qty <= 0 for l in lines) or isinstance(result, str) or result >= 0",
        "isinstance(result, str) or lines or result == 0",
        "result != 'err:line' or any(l.unit_cents < 0 or l.qty <= 0 for l in lines)",
        "result != 'err:code' or code not in ('', 'TEN', 'BULK')",
        "isinstance(result, str) or code in ('', 'TEN', 'BULK')",
        "isinstance(result, str) or all(l.unit_cents >= 0 and l.qty > 0 for l in lines)",
        "isinstance(result, str) or result - _shipping(lines, _subtotal(lines) - _discount(lines, code)) "
        "== _subtotal(lines) - _discount(lines, code)",
    ],
    examples=["total([Line(250, 2), Line(99, 1)], '') == 1098", "total([Line(999, 1)], 'TEN') == 1399",
              "total([Line(1, 1)], 'SAVE') == 'err:code'", "total([Line(1, 50)], 'BULK') == 546",
              "total([Line(1, 9)], 'BULK') == 508", "total([Line(0, 1)], '') == 499",
              "total([Line(-1, 1)], 'SAVE') == 'err:line'", "total([Line(60000, 1)], 'TEN') == 55000",
              "total([Line(2000, 100)], 'BULK') == 195000", "total([Line(3000, 1)], 'TEN') == 3199",
              "total([], '') == 0", "total([Line(5000, 1)], '') == 5000", "total([Line(5500, 1)], 'TEN') == 5449",
              "total([Line(6000, 1)], 'TEN') == 5400"])
def total(lines: list[Line], code: str) -> int | str:
    if any(line.unit_cents < 0 or line.qty <= 0 for line in lines):
        return "err:line"
    if code not in VALID_CODES:
        return "err:code"
    price = _subtotal(lines) - _discount(lines, code)
    return price + _shipping(lines, price)
