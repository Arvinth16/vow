"""Account balances in cents, indexed by account number. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass

from vow.port import contract

_KINDS = ("deposit", "withdraw", "transfer")
BATCH_LIMIT = 500  # cents each account may send (withdrawals + transfers out) within one batch


@contract(
    requires=["all(b >= 0 for b in balances)"],
    ensures=[
        "amount > 0 or result == 'err:amount'",
        "result != 'err:amount' or amount <= 0",
        "result != 'err:kind' or (amount > 0 and kind not in ('deposit', 'withdraw', 'transfer'))",
        "result != 'err:account' or (amount > 0 and kind in ('deposit', 'withdraw', 'transfer') and (not 0 <= src < len(balances) or (kind == 'transfer' and not 0 <= dst < len(balances))))",
        "result != 'err:same' or (amount > 0 and kind == 'transfer' and 0 <= src < len(balances) and 0 <= dst < len(balances) and src == dst)",
        "result != 'err:funds' or (amount > 0 and kind in ('withdraw', 'transfer') and 0 <= src < len(balances) and (kind == 'withdraw' or (0 <= dst < len(balances) and src != dst)) and balances[src] < amount + max(1, -(-amount // 100)))",
        "isinstance(result, str) or len(result) == len(balances)",
        "isinstance(result, str) or all(b >= 0 for b in result)",
        "isinstance(result, str) or result[src] == balances[src] + (amount if kind == 'deposit' else -(amount + max(1, -(-amount // 100))))",
        "isinstance(result, str) or kind != 'transfer' or result[dst] == balances[dst] + amount",
        "isinstance(result, str) or sum(result) == sum(balances) + (amount if kind == 'deposit' else -max(1, -(-amount // 100)) if kind == 'transfer' else -(amount + max(1, -(-amount // 100))))",
        "isinstance(result, str) or all(result[i] == balances[i] for i in range(len(balances)) if i != src and (kind != 'transfer' or i != dst))",
    ],
    examples=["apply([100, 5], 'deposit', 1, 0, 20) == [100, 25]",
              "apply([100], 'deposit', 0, 0, 5) == [105]",
              "apply([100], 'withdraw', 0, 0, 101) == 'err:funds'",
              "apply([100], 'withdraw', 0, 0, 100) == 'err:funds'",
              "apply([100], 'withdraw', 0, 0, 1) == [98]",
              "apply([101], 'withdraw', 0, 0, 100) == [0]",
              "apply([300], 'withdraw', 0, 0, 101) == [197]",
              "apply([100], 'withdraw', 1, 0, 5) == 'err:account'",
              "apply([100], 'withdraw', -1, 0, 5) == 'err:account'",
              "apply([5, 100], 'withdraw', 1, 0, 40) == [5, 59]",
              "apply([100, 5], 'withdraw', 1, 0, 5) == 'err:funds'",
              "apply([100, 5], 'transfer', 0, 1, 40) == [59, 45]",
              "apply([101, 5], 'transfer', 0, 1, 100) == [0, 105]",
              "apply([100, 5], 'transfer', 0, 1, 100) == 'err:funds'",
              "apply([100, 5], 'transfer', 1, 0, 5) == 'err:funds'",
              "apply([100, 5], 'transfer', 0, 0, 5) == 'err:same'",
              "apply([0], 'transfer', 0, 0, 5) == 'err:same'",
              "apply([0, 5], 'transfer', 3, 3, 5) == 'err:account'",
              "apply([100, 5], 'transfer', 0, 2, 5) == 'err:account'",
              "apply([100, 5], 'transfer', 0, -1, 5) == 'err:account'",
              "apply([100, 5], 'transfer', 5, 1, 5) == 'err:account'",
              "apply([100, 5], 'transfer', 0, 1, 0) == 'err:amount'",
              "apply([100], 'transfer', 0, 0, 0) == 'err:amount'",
              "apply([100], 'refund', 0, 0, 5) == 'err:kind'"])
def apply(balances: list[int], kind: str, src: int, dst: int, amount: int) -> list[int] | str:
    if amount <= 0:
        return "err:amount"
    if kind not in _KINDS:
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
    fee = max(1, -(-amount // 100))
    if out[src] < amount + fee:
        return "err:funds"
    out[src] -= amount + fee
    if kind == "transfer":
        out[dst] += amount
    return out


@dataclass(frozen=True)
class Tx:
    kind: str
    src: int
    dst: int
    amount: int


@dataclass(frozen=True)
class Batch:
    balances: list[int]
    failed: list[int]


@contract(
    requires=["all(b >= 0 for b in balances)"],
    ensures=[
        "isinstance(result, Batch)",
        "len(result.balances) == len(balances)",
        "all(b >= 0 for b in result.balances)",
        "all(0 <= i < len(txs) for i in result.failed)",
        "all(a < b for a, b in zip(result.failed, result.failed[1:]))",
        "all(sum(t.amount for j, t in enumerate(txs) if j not in result.failed and t.kind in ('withdraw', 'transfer') and t.src == a) <= 500 for a in range(len(balances)))",
        "sum(result.balances) == sum(balances) + sum((t.amount if t.kind == 'deposit' else -(t.amount + max(1, -(-t.amount // 100))) if t.kind == 'withdraw' else -max(1, -(-t.amount // 100))) for j, t in enumerate(txs) if j not in result.failed)",
    ],
    examples=["apply_all([100, 5], [Tx('withdraw', 0, 0, 40)]) == Batch([59, 5], [])",
              "apply_all([7], []) == Batch([7], [])",
              "apply_all([10], [Tx('withdraw', 0, 0, 100), Tx('refund', 0, 0, 1), Tx('withdraw', 0, 0, 5)]) == Batch([4], [0, 1])",
              "apply_all([1000], [Tx('withdraw', 0, 0, 300), Tx('withdraw', 0, 0, 200), Tx('withdraw', 0, 0, 1)]) == Batch([495], [2])",
              "apply_all([1000], [Tx('withdraw', 0, 0, 501), Tx('withdraw', 0, 0, 500)]) == Batch([495], [0])",
              "apply_all([0], [Tx('deposit', 0, 0, 600), Tx('withdraw', 0, 0, 500)]) == Batch([95], [])",
              "apply_all([1000, 0], [Tx('transfer', 0, 1, 400), Tx('transfer', 0, 1, 101)]) == Batch([596, 400], [1])"])
def apply_all(balances: list[int], txs: list[Tx]) -> Batch:
    current = list(balances)
    sent = [0] * len(balances)
    failed: list[int] = []
    for i, tx in enumerate(txs):
        result = apply(current, tx.kind, tx.src, tx.dst, tx.amount)
        if isinstance(result, str):
            failed.append(i)
            continue
        outgoing = tx.kind in ("withdraw", "transfer")
        if outgoing and sent[tx.src] + tx.amount > BATCH_LIMIT:
            failed.append(i)
            continue
        if outgoing:
            sent[tx.src] += tx.amount
        current = result
    return Batch(balances=current, failed=failed)
