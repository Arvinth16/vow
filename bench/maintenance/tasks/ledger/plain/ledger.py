"""Account balances in cents, indexed by account number. See SPEC.md."""
from __future__ import annotations


def apply(balances: list[int], kind: str, src: int, dst: int, amount: int) -> list[int] | str:
    if amount <= 0:
        return "err:amount"
    if kind not in ("deposit", "withdraw"):
        return "err:kind"
    if not 0 <= src < len(balances):
        return "err:account"
    out = list(balances)
    if kind == "deposit":
        out[src] += amount
        return out
    if out[src] < amount:
        return "err:funds"
    out[src] -= amount
    return out
