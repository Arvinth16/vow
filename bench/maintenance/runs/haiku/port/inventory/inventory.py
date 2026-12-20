"""Stock with reservations. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass

from vow.port import contract


@dataclass(frozen=True)
class Item:
    sku: str
    qty: int
    reserved: int


@dataclass(frozen=True)
class Req:
    sku: str
    n: int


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
        "(result == 'err:sku') == (n > 0 and sku not in [it.sku for it in items])",
        "(result == 'err:stock') == (n > 0 and sku in [it.sku for it in items] and next(it.qty - it.reserved for it in items if it.sku == sku) < n)",
        "isinstance(result, str) or [it.sku for it in result] == [it.sku for it in items]",
        "isinstance(result, str) or all(0 <= it.reserved <= it.qty for it in result)",
        "isinstance(result, str) or sum(it.reserved for it in result) == sum(it.reserved for it in items) + n",
        "isinstance(result, str) or [it.qty for it in result] == [it.qty for it in items]",
    ],
    examples=[
        "reserve([Item('a', 5, 1)], 'a', 5) == 'err:stock'",
        "reserve([Item('a', 5, 1)], 'a', 0) == 'err:amount'",
        "reserve([Item('a', 5, 1)], 'z', 1) == 'err:sku'",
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
        "isinstance(result, str) or [(it.sku, it.reserved) for it in result] == [(it.sku, it.reserved) for it in items] + ([] if sku in [it.sku for it in items] else [(sku, 0)])",
        "isinstance(result, str) or [it.qty for it in result] == [it.qty + (n if it.sku == sku else 0) for it in items] + ([] if sku in [it.sku for it in items] else [n])",
        "isinstance(result, str) or all(0 <= it.reserved <= it.qty for it in result)",
        "isinstance(result, str) or len({it.sku for it in result}) == len(result)",
    ],
    examples=[
        "restock([Item('a', 5, 1)], 'a', 3) == [Item('a', 8, 1)]",
        "restock([Item('a', 5, 1)], 'z', 2) == [Item('a', 5, 1), Item('z', 2, 0)]",
        "restock([Item('a', 5, 1)], 'a', 0) == 'err:amount'",
    ])
def restock(items: list[Item], sku: str, n: int) -> list[Item] | str:
    if n <= 0:
        return "err:amount"
    k = _find(items, sku)
    if k < 0:
        return list(items) + [Item(sku, n, 0)]
    return _replace(items, k, items[k].qty + n, items[k].reserved)


@contract(
    requires=["all(0 <= it.reserved <= it.qty for it in items)", "len({it.sku for it in items}) == len(items)"],
    ensures=[
        "isinstance(result, str) or [it.sku for it in result] == [it.sku for it in items]",
        "isinstance(result, str) or all(0 <= it.reserved <= it.qty for it in result)",
        "isinstance(result, str) or [it.qty for it in result] == [it.qty for it in items]",
        "isinstance(result, str) or sum(it.reserved for it in result) == sum(it.reserved for it in items) + sum(r.n for r in reqs)",
        "(not isinstance(result, str)) or result in ('err:amount', 'err:sku', 'err:stock')",
    ],
    examples=[
        "reserve_many([Item('a', 5, 1), Item('b', 2, 0)], [Req('a', 2), Req('b', 1)]) == [Item('a', 5, 3), Item('b', 2, 1)]",
        "reserve_many([Item('a', 5, 1)], []) == [Item('a', 5, 1)]",
        "reserve_many([Item('a', 5, 1), Item('b', 2, 0)], [Req('a', 1), Req('b', 3)]) == 'err:stock'",
        "reserve_many([Item('a', 5, 1)], [Req('a', 1), Req('z', 1)]) == 'err:sku'",
        "reserve_many([Item('a', 5, 1)], [Req('a', 1), Req('a', 0)]) == 'err:amount'",
    ])
def reserve_many(items: list[Item], reqs: list[Req]) -> list[Item] | str:
    cur = items
    for r in reqs:
        res = reserve(cur, r.sku, r.n)
        if isinstance(res, str):
            return res
        cur = res
    return cur


@contract(
    requires=["all(0 <= it.reserved <= it.qty for it in items)", "len({it.sku for it in items}) == len(items)"],
    ensures=[
        "(result == 'err:amount') == (n <= 0)",
        "(result == 'err:sku') == (n > 0 and sku not in [it.sku for it in items])",
        "(result == 'err:reserved') == (n > 0 and sku in [it.sku for it in items] and n > next(it.reserved for it in items if it.sku == sku))",
        "isinstance(result, str) or [it.sku for it in result] == [it.sku for it in items]",
        "isinstance(result, str) or all(0 <= it.reserved <= it.qty for it in result)",
        "isinstance(result, str) or sum(it.reserved for it in result) == sum(it.reserved for it in items) - n",
        "isinstance(result, str) or [it.qty for it in result] == [it.qty for it in items]",
    ],
    examples=[
        "release([Item('a', 5, 1)], 'a', 1) == [Item('a', 5, 0)]",
        "release([Item('a', 5, 1)], 'a', 2) == 'err:reserved'",
        "release([Item('a', 5, 1)], 'a', 0) == 'err:amount'",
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
        "(result == 'err:sku') == (n > 0 and sku not in [it.sku for it in items])",
        "(result == 'err:reserved') == (n > 0 and sku in [it.sku for it in items] and n > next(it.reserved for it in items if it.sku == sku))",
        "isinstance(result, str) or [it.sku for it in result] == [it.sku for it in items]",
        "isinstance(result, str) or all(0 <= it.reserved <= it.qty for it in result)",
        "isinstance(result, str) or sum(it.reserved for it in result) == sum(it.reserved for it in items) - n",
        "isinstance(result, str) or sum(it.qty for it in result) == sum(it.qty for it in items) - n",
    ],
    examples=[
        "ship([Item('a', 5, 1)], 'a', 1) == [Item('a', 4, 0)]",
        "ship([Item('a', 5, 1)], 'a', 2) == 'err:reserved'",
        "ship([Item('a', 5, 1)], 'a', 0) == 'err:amount'",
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
        "result == sorted(it.sku for it in items if it.qty - it.reserved < threshold)",
        "all(s < t for s, t in zip(result, result[1:]))",
    ],
    examples=[
        "low_stock([Item('a', 5, 1), Item('b', 2, 2)], 1) == ['b']",
        "low_stock([Item('a', 5, 1), Item('b', 2, 2)], 5) == ['a', 'b']",
        "low_stock([Item('b', 2, 0), Item('a', 5, 1)], 4) == ['b']",
        "low_stock([Item('a', 5, 1)], 4) == []",
    ])
def low_stock(items: list[Item], threshold: int) -> list[str]:
    return sorted(it.sku for it in items if it.qty - it.reserved < threshold)
