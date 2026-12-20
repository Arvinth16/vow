"""Account balances in cents, indexed by account number. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass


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
    cost = amount + withdrawal_fee(amount)
    if out[src] < cost:
        return "err:funds"
    out[src] -= cost
    if kind == "transfer":
        out[dst] += amount
    return out


def withdrawal_fee(amount: int) -> int:
    """1% of amount, rounded up to the next cent, minimum 1 cent."""
    return max(1, (amount + 99) // 100)


SEND_LIMIT = 500  # cents each account may send (withdrawals + transfers out, amounts only) per batch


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


def apply_all(balances: list[int], txs: list[Tx]) -> Batch:
    """Apply txs in order. Rejected or over-limit txs are skipped and their indexes recorded in failed."""
    current = list(balances)
    sent: dict[int, int] = {}
    failed: list[int] = []
    for i, tx in enumerate(txs):
        result = apply(current, tx.kind, tx.src, tx.dst, tx.amount)
        if isinstance(result, str):
            failed.append(i)
            continue
        if tx.kind in ("withdraw", "transfer"):
            total = sent.get(tx.src, 0) + tx.amount
            if total > SEND_LIMIT:
                failed.append(i)
                continue
            sent[tx.src] = total
        current = result
    return Batch(balances=current, failed=failed)
