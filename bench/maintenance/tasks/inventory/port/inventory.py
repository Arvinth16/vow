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
        "isinstance(result, str) or [it.sku for it in result] == [it.sku for it in items]",
        "isinstance(result, str) or all(0 <= it.reserved <= it.qty for it in result)",
        "isinstance(result, str) or sum(it.reserved for it in result) == sum(it.reserved for it in items) + n",
        "isinstance(result, str) or [it.qty for it in result] == [it.qty for it in items]",
    ],
    examples=["reserve([Item('a', 5, 1)], 'a', 5) == 'err:stock'"])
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
