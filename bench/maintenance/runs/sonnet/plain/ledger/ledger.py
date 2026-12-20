"""Account balances in cents, indexed by account number. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass


def _fee(amount: int) -> int:
    """1% of amount rounded up to the next cent, minimum 1 cent."""
    return max(1, (amount + 99) // 100)


def apply(balances: list[int], kind: str, src: int, dst: int, amount: int) -> list[int] | str:
    if amount <= 0:
        return "err:amount"
    if kind not in ("deposit", "withdraw", "transfer"):
        return "err:kind"
    if not 0 <= src < len(balances):
        return "err:account"
    if kind == "transfer":
        if not 0 <= dst < len(balances):
            return "err:account"
        if src == dst:
            return "err:same"
    out = list(balances)
    if kind == "deposit":
        out[src] += amount
        return out
    fee = _fee(amount)
    if out[src] < amount + fee:
        return "err:funds"
    out[src] -= amount + fee
    if kind == "transfer":
        out[dst] += amount
    return out


@dataclass
class Tx:
    kind: str
    src: int
    dst: int
    amount: int


@dataclass
class Batch:
    balances: list[int]
    failed: list[int]


SEND_LIMIT = 500


def apply_all(balances: list[int], txs: list[Tx]) -> Batch:
    current = list(balances)
    failed: list[int] = []
    sent: dict[int, int] = {}
    for i, tx in enumerate(txs):
        res = apply(current, tx.kind, tx.src, tx.dst, tx.amount)
        if isinstance(res, str):
            failed.append(i)
            continue
        if tx.kind in ("withdraw", "transfer"):
            if sent.get(tx.src, 0) + tx.amount > SEND_LIMIT:
                failed.append(i)
                continue
            sent[tx.src] = sent.get(tx.src, 0) + tx.amount
        current = res
    return Batch(current, failed)
