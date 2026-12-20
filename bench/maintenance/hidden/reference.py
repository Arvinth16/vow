"""Reference behaviour of the four maintenance tasks after all three change requests.

Errors are returned as "err:<code>" strings. Solutions written in Vow return Err("<code>"), which the
harness maps to the same string.
"""
from __future__ import annotations

from dataclasses import dataclass


# ---------------------------------------------------------------- ledger

@dataclass
class Tx:
    kind: str
    src: int
    dst: int
    amount: int


@dataclass
class Batch:
    balances: list
    failed: list


def fee(amount: int) -> int:
    return max(1, (amount + 99) // 100)


def apply(balances, kind, src, dst, amount):
    if amount <= 0:
        return "err:amount"
    if kind not in ("deposit", "withdraw", "transfer"):
        return "err:kind"
    n = len(balances)
    if not 0 <= src < n or (kind == "transfer" and not 0 <= dst < n):
        return "err:account"
    if kind == "transfer" and src == dst:
        return "err:same"
    out = list(balances)
    if kind == "deposit":
        out[src] += amount
        return out
    if out[src] < amount + fee(amount):
        return "err:funds"
    out[src] -= amount + fee(amount)
    if kind == "transfer":
        out[dst] += amount
    return out


def apply_all(balances, txs):
    cur = list(balances)
    out_by = [0] * len(balances)
    failed = []
    for i, t in enumerate(txs):
        r = apply(cur, t.kind, t.src, t.dst, t.amount)
        if isinstance(r, str):
            failed.append(i)
            continue
        if t.kind in ("withdraw", "transfer"):
            if out_by[t.src] + t.amount > 500:
                failed.append(i)
                continue
            out_by[t.src] += t.amount
        cur = r
    return Batch(cur, failed)


# ---------------------------------------------------------------- booking

@dataclass
class Booking:
    start: int
    end: int


def book(cal, start, end):
    if start >= end or start < 0:
        return "err:range"
    if end - start > 1440:
        return "err:long"
    for b in cal:
        if start < b.end + 10 and b.start < end + 10:
            return "err:overlap"
    if sum(1 for b in cal if b.start // 1440 == start // 1440) >= 8:
        return "err:full"
    return sorted(list(cal) + [Booking(start, end)], key=lambda b: b.start)


def cancel(cal, start):
    if not any(b.start == start for b in cal):
        return "err:missing"
    return [b for b in cal if b.start != start]


# ---------------------------------------------------------------- pricing

@dataclass
class Line:
    unit_cents: int
    qty: int


def total(lines, code):
    if any(l.unit_cents < 0 or l.qty <= 0 for l in lines):
        return "err:line"
    if code not in ("", "TEN", "BULK"):
        return "err:code"
    sub = sum(l.unit_cents * l.qty for l in lines)
    disc = 0
    if code == "TEN":
        disc = sub * 10 // 100
    elif code == "BULK":
        disc = sum((l.unit_cents * l.qty * 5 + 50) // 100 for l in lines if l.qty >= 10)
    disc = min(disc, 5000, sub)
    after = sub - disc
    ship = 0 if not lines else (499 if after < 5000 else 0)
    return after + ship


# ---------------------------------------------------------------- inventory

@dataclass
class Item:
    sku: str
    qty: int
    reserved: int


@dataclass
class Req:
    sku: str
    n: int


def _find(items, sku):
    return next((i for i, it in enumerate(items) if it.sku == sku), -1)


def _with(items, k, qty, reserved):
    out = list(items)
    out[k] = Item(items[k].sku, qty, reserved)
    return out


def reserve(items, sku, n):
    if n <= 0:
        return "err:amount"
    k = _find(items, sku)
    if k < 0:
        return "err:sku"
    it = items[k]
    if it.qty - it.reserved < n:
        return "err:stock"
    return _with(items, k, it.qty, it.reserved + n)


def release(items, sku, n):
    if n <= 0:
        return "err:amount"
    k = _find(items, sku)
    if k < 0:
        return "err:sku"
    if n > items[k].reserved:
        return "err:reserved"
    return _with(items, k, items[k].qty, items[k].reserved - n)


def ship(items, sku, n):
    if n <= 0:
        return "err:amount"
    k = _find(items, sku)
    if k < 0:
        return "err:sku"
    if n > items[k].reserved:
        return "err:reserved"
    return _with(items, k, items[k].qty - n, items[k].reserved - n)


def restock(items, sku, n):
    if n <= 0:
        return "err:amount"
    k = _find(items, sku)
    if k < 0:
        return list(items) + [Item(sku, n, 0)]
    return _with(items, k, items[k].qty + n, items[k].reserved)


def reserve_many(items, reqs):
    cur = list(items)
    for r in reqs:
        cur = reserve(cur, r.sku, r.n)
        if isinstance(cur, str):
            return cur
    return cur


def low_stock(items, threshold):
    return sorted({it.sku for it in items if it.qty - it.reserved < threshold})
