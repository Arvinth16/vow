"""Cart pricing in cents. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass

from vow.port import contract


@dataclass(frozen=True)
class Line:
    unit_cents: int
    qty: int


# In the clauses below: S = subtotal, N = price after discount, ship = shipping.
#   S = sum(l.unit_cents * l.qty for l in lines)
#   N = S - min(discount, 5000, S)
#   ship = 499 if lines and N < 5000 else 0
@contract(
    ensures=[
        "not any(l.unit_cents < 0 or l.qty <= 0 for l in lines) or result == 'err:line'",
        "any(l.unit_cents < 0 or l.qty <= 0 for l in lines) or code in ('', 'TEN', 'BULK') or result == 'err:code'",
        "isinstance(result, str) or code in ('', 'TEN', 'BULK')",
        "isinstance(result, str) or len(lines) > 0 or result == 0",
        "isinstance(result, str) or result >= 0",
        # no code: price is subtotal, plus shipping when it is below 5000
        "isinstance(result, str) or code != '' or result == sum(l.unit_cents * l.qty for l in lines) "
        "+ (499 if len(lines) > 0 and sum(l.unit_cents * l.qty for l in lines) < 5000 else 0)",
        # TEN: 10% rounded down, capped at 5000 (and at the subtotal)
        "isinstance(result, str) or code != 'TEN' or result == "
        "(sum(l.unit_cents * l.qty for l in lines) - min(sum(l.unit_cents * l.qty for l in lines) * 10 // 100, 5000)) "
        "+ (499 if len(lines) > 0 and (sum(l.unit_cents * l.qty for l in lines) "
        "- min(sum(l.unit_cents * l.qty for l in lines) * 10 // 100, 5000)) < 5000 else 0)",
        # BULK: 5% per line with qty >= 10, half up, capped at 5000 (and at the subtotal)
        "isinstance(result, str) or code != 'BULK' or result == "
        "(sum(l.unit_cents * l.qty for l in lines) "
        "- min(sum((l.unit_cents * l.qty * 5 + 50) // 100 for l in lines if l.qty >= 10), 5000, "
        "sum(l.unit_cents * l.qty for l in lines))) "
        "+ (499 if len(lines) > 0 and (sum(l.unit_cents * l.qty for l in lines) "
        "- min(sum((l.unit_cents * l.qty * 5 + 50) // 100 for l in lines if l.qty >= 10), 5000, "
        "sum(l.unit_cents * l.qty for l in lines))) < 5000 else 0)",
        # price before shipping never drops more than 5000 below the subtotal; shipping is 0 or 499
        "isinstance(result, str) or result >= sum(l.unit_cents * l.qty for l in lines) - 5000",
        "isinstance(result, str) or result <= sum(l.unit_cents * l.qty for l in lines) + 499",
    ],
    examples=["total([Line(250, 2), Line(99, 1)], '') == 1098",
              "total([Line(999, 1)], 'TEN') == 1399",
              "total([Line(1, 1)], 'SAVE') == 'err:code'",
              "total([Line(5, 10), Line(100, 9)], 'BULK') == 1446",
              "total([Line(1, 10)], 'BULK') == 508",
              "total([Line(1, 50)], 'BULK') == 546",
              "total([Line(1000, 10)], 'BULK') == 9500",
              "total([Line(0, 1)], '') == 499",
              "total([Line(-1, 1)], 'SAVE') == 'err:line'",
              "total([Line(100000, 1)], 'TEN') == 95000", "total([Line(50000, 1)], 'TEN') == 45000",
              "total([Line(100000, 10)], 'BULK') == 995000", "total([Line(4000, 10)], 'BULK') == 38000",
              "total([Line(5000, 10), Line(2000, 10)], 'BULK') == 66500",
              "total([], '') == 0", "total([], 'TEN') == 0", "total([], 'BULK') == 0",
              "total([], 'SAVE') == 'err:code'",
              "total([Line(4999, 1)], '') == 5498", "total([Line(5000, 1)], '') == 5000",
              "total([Line(5001, 1)], '') == 5001",
              "total([Line(5555, 1)], 'TEN') == 5000",
              "total([Line(5500, 1)], 'TEN') == 5449",
              "total([Line(5550, 1)], 'TEN') == 5494"])
def total(lines: list[Line], code: str) -> int | str:
    if any(line.unit_cents < 0 or line.qty <= 0 for line in lines):
        return "err:line"
    if code not in ("", "TEN", "BULK"):
        return "err:code"
    subtotal = sum(line.unit_cents * line.qty for line in lines)
    if code == "TEN":
        discount = subtotal * 10 // 100
    elif code == "BULK":
        discount = sum((line.unit_cents * line.qty * 5 + 50) // 100 for line in lines if line.qty >= 10)
    else:
        discount = 0
    discount = min(discount, 5000, subtotal)
    price = subtotal - discount
    if lines and price < 5000:
        price += 499
    return price
