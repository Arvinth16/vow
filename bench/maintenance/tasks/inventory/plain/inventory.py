"""Stock with reservations. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass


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


def reserve(items: list[Item], sku: str, n: int) -> list[Item] | str:
    if n <= 0:
        return "err:amount"
    k = _find(items, sku)
    if k < 0:
        return "err:sku"
    if items[k].qty - items[k].reserved < n:
        return "err:stock"
    return _replace(items, k, items[k].qty, items[k].reserved + n)


def release(items: list[Item], sku: str, n: int) -> list[Item] | str:
    if n <= 0:
        return "err:amount"
    k = _find(items, sku)
    if k < 0:
        return "err:sku"
    if n > items[k].reserved:
        return "err:reserved"
    return _replace(items, k, items[k].qty, items[k].reserved - n)


def ship(items: list[Item], sku: str, n: int) -> list[Item] | str:
    if n <= 0:
        return "err:amount"
    k = _find(items, sku)
    if k < 0:
        return "err:sku"
    if n > items[k].reserved:
        return "err:reserved"
    return _replace(items, k, items[k].qty - n, items[k].reserved - n)
