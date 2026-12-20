"""Stock with reservations. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass

from vow.port import contract


@dataclass(frozen=True)
class Item:
    sku: str
    qty: int
    reserved: int


def _find(items: list[Item], sku: str) -> int:
    for i, it in enumerate(items):
        if it.sku == sku:
            return i
    return -1


def _replace(items: list[Item], k: int, qty: int, reserved: int) -> list[Item]:
    out = list(items)
    out[k] = Item(items[k].sku, qty, reserved)
    return out


@contract(
    requires=["all(0 <= it.reserved <= it.qty for it in items)", "len({it.sku for it in items}) == len(items)"],
    ensures=[
        "(result == 'err:amount') == (n <= 0)",
        "(result == 'err:sku') == (n > 0 and not any(it.sku == sku for it in items))",
        "(result == 'err:stock') == (n > 0 and any(it.sku == sku for it in items) and any(it.sku == sku and it.qty - it.reserved < n for it in items))",
        "isinstance(result, str) or [it.sku for it in result] == [it.sku for it in items]",
        "isinstance(result, str) or all(0 <= it.reserved <= it.qty for it in result)",
        "isinstance(result, str) or sum(it.reserved for it in result) == sum(it.reserved for it in items) + n",
        "isinstance(result, str) or [it.qty for it in result] == [it.qty for it in items]",
    ],
    examples=[
        "reserve([Item('a', 5, 1)], 'a', 5) == 'err:stock'",
        "reserve([Item('a', 5, 1)], 'a', 4) == [Item('a', 5, 5)]",
    ])
def reserve(items: list[Item], sku: str, n: int) -> list[Item] | str:
    if n <= 0:
        return "err:amount"
    k = _find(items, sku)
    if k < 0:
        return "err:sku"
    if items[k].qty - items[k].reserved < n:
        return "err:stock"
    return _replace(items, k, items[k].qty, items[k].reserved + n)


@contract(
    requires=["all(0 <= it.reserved <= it.qty for it in items)", "len({it.sku for it in items}) == len(items)"],
    ensures=[
        "(result == 'err:amount') == (n <= 0)",
        "(result == 'err:sku') == (n > 0 and not any(it.sku == sku for it in items))",
        "(result == 'err:reserved') == (n > 0 and any(it.sku == sku for it in items) and any(it.sku == sku and n > it.reserved for it in items))",
        "isinstance(result, str) or [it.sku for it in result] == [it.sku for it in items]",
        "isinstance(result, str) or all(0 <= it.reserved <= it.qty for it in result)",
        "isinstance(result, str) or sum(it.reserved for it in result) == sum(it.reserved for it in items) - n",
        "isinstance(result, str) or [it.qty for it in result] == [it.qty for it in items]",
    ])
def release(items: list[Item], sku: str, n: int) -> list[Item] | str:
    if n <= 0:
        return "err:amount"
    k = _find(items, sku)
    if k < 0:
        return "err:sku"
    if n > items[k].reserved:
        return "err:reserved"
    return _replace(items, k, items[k].qty, items[k].reserved - n)


@contract(
    requires=["all(0 <= it.reserved <= it.qty for it in items)", "len({it.sku for it in items}) == len(items)"],
    ensures=[
        "(result == 'err:amount') == (n <= 0)",
        "(result == 'err:sku') == (n > 0 and not any(it.sku == sku for it in items))",
        "(result == 'err:reserved') == (n > 0 and any(it.sku == sku for it in items) and any(it.sku == sku and n > it.reserved for it in items))",
        "isinstance(result, str) or [it.sku for it in result] == [it.sku for it in items]",
        "isinstance(result, str) or all(0 <= it.reserved <= it.qty for it in result)",
        "isinstance(result, str) or sum(it.reserved for it in result) == sum(it.reserved for it in items) - n",
        "isinstance(result, str) or sum(it.qty for it in result) == sum(it.qty for it in items) - n",
    ])
def ship(items: list[Item], sku: str, n: int) -> list[Item] | str:
    if n <= 0:
        return "err:amount"
    k = _find(items, sku)
    if k < 0:
        return "err:sku"
    if n > items[k].reserved:
        return "err:reserved"
    return _replace(items, k, items[k].qty - n, items[k].reserved - n)


@contract(
    requires=["all(0 <= it.reserved <= it.qty for it in items)", "len({it.sku for it in items}) == len(items)"],
    ensures=[
        "(result == 'err:amount') == (n <= 0)",
        "isinstance(result, str) or [it.sku for it in result][:len(items)] == [it.sku for it in items]",
        "isinstance(result, str) or len(result) == len(items) + (0 if any(it.sku == sku for it in items) else 1)",
        "isinstance(result, str) or all(0 <= it.reserved <= it.qty for it in result)",
        "isinstance(result, str) or sum(it.qty for it in result) == sum(it.qty for it in items) + n",
        "isinstance(result, str) or sum(it.reserved for it in result) == sum(it.reserved for it in items)",
        "isinstance(result, str) or [it.reserved for it in result][:len(items)] == [it.reserved for it in items]",
        "isinstance(result, str) or sum(it.qty for it in result if it.sku == sku) == sum(it.qty for it in items if it.sku == sku) + n",
        "isinstance(result, str) or [it for it in result if it.sku != sku] == [it for it in items if it.sku != sku]",
    ],
    examples=["restock([Item('a', 5, 1)], 'b', 3) == [Item('a', 5, 1), Item('b', 3, 0)]"])
def restock(items: list[Item], sku: str, n: int) -> list[Item] | str:
    if n <= 0:
        return "err:amount"
    k = _find(items, sku)
    if k < 0:
        return list(items) + [Item(sku, n, 0)]
    return _replace(items, k, items[k].qty + n, items[k].reserved)


@dataclass(frozen=True)
class Req:
    sku: str
    n: int


@contract(
    requires=["all(0 <= it.reserved <= it.qty for it in items)", "len({it.sku for it in items}) == len(items)"],
    ensures=[
        "isinstance(result, str) or [it.sku for it in result] == [it.sku for it in items]",
        "isinstance(result, str) or [it.qty for it in result] == [it.qty for it in items]",
        "isinstance(result, str) or all(0 <= it.reserved <= it.qty for it in result)",
        "isinstance(result, str) or sum(it.reserved for it in result) == sum(it.reserved for it in items) + sum(r.n for r in reqs)",
        "not isinstance(result, str) or result.startswith('err:')",
        "len(reqs) > 0 or result == items",
        "any(r.n <= 0 for r in reqs) == False or isinstance(result, str)",
        "all(r.n > 0 and any(it.sku == r.sku for it in items) for r in reqs) or isinstance(result, str)",
    ],
    examples=[
        "reserve_many([Item('a', 5, 1)], [Req('a', 2), Req('a', 2)]) == [Item('a', 5, 5)]",
        "reserve_many([Item('a', 5, 1)], [Req('a', 2), Req('a', 3)]) == 'err:stock'",
    ])
def reserve_many(items: list[Item], reqs: list[Req]) -> list[Item] | str:
    cur = items
    for r in reqs:
        out = reserve(cur, r.sku, r.n)
        if isinstance(out, str):
            return out
        cur = out
    return list(cur)


@contract(
    requires=["all(0 <= it.reserved <= it.qty for it in items)", "len({it.sku for it in items}) == len(items)"],
    ensures=[
        "result == sorted(result)",
        "set(result) == {it.sku for it in items if it.qty - it.reserved < threshold}",
        "len(result) == len(set(result))",
    ],
    examples=["low_stock([Item('b', 2, 1), Item('a', 5, 1), Item('c', 3, 0)], 4) == ['b', 'c']"])
def low_stock(items: list[Item], threshold: int) -> list[str]:
    return sorted(it.sku for it in items if it.qty - it.reserved < threshold)
