"""Account balances in cents, indexed by account number. See SPEC.md."""
from __future__ import annotations

from vow.port import contract


@contract(
    requires=["all(b >= 0 for b in balances)"],
    ensures=[
        "amount > 0 or result == 'err:amount'",
        "isinstance(result, str) or len(result) == len(balances)",
        "isinstance(result, str) or all(b >= 0 for b in result)",
        "isinstance(result, str) or sum(result) == sum(balances) + (amount if kind == 'deposit' else -amount)",
        "isinstance(result, str) or all(result[i] == balances[i] for i in range(len(balances)) if i != src)",
    ],
    examples=["apply([100, 5], 'deposit', 1, 0, 20) == [100, 25]",
              "apply([100], 'withdraw', 0, 0, 101) == 'err:funds'"])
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
