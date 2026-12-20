"""Account balances in cents, indexed by account number. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass

from vow.port import contract

SEND_LIMIT = 500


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


@contract(
    requires=["amount >= 1"],
    ensures=[
        "result >= 1",
        "result * 100 >= amount",
        "(result - 1) * 100 < amount",
    ],
    examples=["fee(1) == 1", "fee(100) == 1", "fee(101) == 2", "fee(200) == 2", "fee(201) == 3"])
def fee(amount: int) -> int:
    return (amount + 99) // 100


@contract(
    requires=["all(b >= 0 for b in balances)"],
    ensures=[
        "amount > 0 or result == 'err:amount'",
        "amount <= 0 or kind in ('deposit', 'withdraw', 'transfer') or result == 'err:kind'",
        "isinstance(result, str) or len(result) == len(balances)",
        "isinstance(result, str) or all(b >= 0 for b in result)",
        "isinstance(result, str) or sum(result) == sum(balances) + (amount if kind == 'deposit' else -amount - fee(amount) if kind == 'withdraw' else -fee(amount))",
        "isinstance(result, str) or result[src] == balances[src] + (amount if kind == 'deposit' else -amount - fee(amount))",
        "isinstance(result, str) or kind != 'transfer' or result[dst] == balances[dst] + amount",
        "isinstance(result, str) or all(result[i] == balances[i] for i in range(len(balances)) if i != src and not (kind == 'transfer' and i == dst))",
        "amount <= 0 or kind not in ('deposit', 'withdraw', 'transfer') or (0 <= src < len(balances) and (kind != 'transfer' or 0 <= dst < len(balances))) or result == 'err:account'",
        "not (amount > 0 and kind == 'transfer' and 0 <= src < len(balances) and 0 <= dst < len(balances) and src == dst) or result == 'err:same'",
        "not (amount > 0 and kind in ('deposit', 'withdraw', 'transfer') and 0 <= src < len(balances) and (kind != 'transfer' or (0 <= dst < len(balances) and src != dst))) or (not isinstance(result, str)) == (kind == 'deposit' or balances[src] >= amount + fee(amount))",
    ],
    examples=["apply([100, 5], 'deposit', 1, 0, 20) == [100, 25]",
              "apply([100], 'withdraw', 0, 0, 101) == 'err:funds'",
              "apply([100], 'withdraw', 0, 0, 99) == [0]",
              "apply([100], 'withdraw', 0, 0, 100) == 'err:funds'",
              "apply([103], 'withdraw', 0, 0, 101) == [0]",
              "apply([5, 6], 'deposit', -1, 0, 3) == 'err:account'",
              "apply([5, 6], 'deposit', 2, 0, 3) == 'err:account'",
              "apply([100, 50], 'withdraw', 1, 0, 10) == [100, 39]",
              "apply([0, 50], 'withdraw', 1, 0, 10) == [0, 39]",
              "apply([100, 5], 'withdraw', 1, 0, 10) == 'err:funds'",
              "apply([100, 5, 7], 'transfer', 0, 2, 50) == [49, 5, 57]",
              "apply([100, 5, 7], 'transfer', 2, 0, 3) == [103, 5, 3]",
              "apply([51, 5], 'transfer', 0, 1, 50) == [0, 55]",
              "apply([50, 5], 'transfer', 0, 1, 50) == 'err:funds'",
              "apply([100, 5], 'transfer', 0, 2, 5) == 'err:account'",
              "apply([100, 5], 'transfer', 0, -1, 5) == 'err:account'",
              "apply([100, 5], 'transfer', 2, 0, 5) == 'err:account'",
              "apply([100, 5], 'transfer', -1, 0, 5) == 'err:account'",
              "apply([100, 5], 'transfer', 1, 1, 5) == 'err:same'",
              "apply([100, 5], 'transfer', 1, 1, 500) == 'err:same'",
              "apply([100, 5], 'transfer', 0, 5, 500) == 'err:account'",
              "apply([100, 5], 'refund', 0, 1, 0) == 'err:amount'",
              "apply([100, 5], 'refund', 9, 9, 5) == 'err:kind'"])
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
    cost = amount + fee(amount)
    if out[src] < cost:
        return "err:funds"
    out[src] -= cost
    if kind == "transfer":
        out[dst] += amount
    return out


@contract(
    requires=["all(b >= 0 for b in balances)"],
    ensures=[
        "len(result.balances) == len(balances)",
        "all(b >= 0 for b in result.balances)",
        "all(0 <= f < len(txs) for f in result.failed)",
        "result.failed == sorted(set(result.failed))",
        "bool(txs) or (result.balances == balances and result.failed == [])",
        "all(i in result.failed for i, t in enumerate(txs) if t.amount <= 0)",
        "all(sum(t.amount for i, t in enumerate(txs) if i not in result.failed and t.kind in ('withdraw', 'transfer') and t.src == a) <= 500 for a in range(len(balances)))",
        "sum(result.balances) == sum(balances) + sum((t.amount if t.kind == 'deposit' else -t.amount - fee(t.amount) if t.kind == 'withdraw' else -fee(t.amount)) for i, t in enumerate(txs) if i not in result.failed)",
        "len(txs) != 1 or (0 in result.failed) == (isinstance(apply(balances, txs[0].kind, txs[0].src, txs[0].dst, txs[0].amount), str) or (txs[0].kind != 'deposit' and txs[0].amount > 500))",
        "len(txs) != 1 or 0 in result.failed or result.balances == apply(balances, txs[0].kind, txs[0].src, txs[0].dst, txs[0].amount)",
    ],
    examples=["apply_all([100], []) == Batch([100], [])",
              "apply_all([1000, 0], [Tx('withdraw', 0, 0, 300), Tx('transfer', 0, 1, 200), Tx('withdraw', 0, 0, 1)]) == Batch([1000 - 303 - 202, 200], [2])",
              "apply_all([1000, 0], [Tx('withdraw', 0, 0, 501), Tx('withdraw', 0, 0, 500)]) == Batch([495, 0], [0])",
              "apply_all([1000, 0], [Tx('withdraw', 0, 0, 400), Tx('withdraw', 0, 0, 101), Tx('withdraw', 0, 0, 100)]) == Batch([1000 - 404 - 101, 0], [1])",
              "apply_all([10, 1000], [Tx('withdraw', 0, 0, 20), Tx('withdraw', 1, 1, 500), Tx('withdraw', 0, 0, 5)]) == Batch([4, 495], [0])",
              "apply_all([1000, 0], [Tx('deposit', 0, 0, 900), Tx('deposit', 0, 0, 900), Tx('withdraw', 0, 0, 500)]) == Batch([1000 + 1800 - 505, 0], [])",
              "apply_all([1000, 0], [Tx('refund', 0, 0, 5), Tx('transfer', 0, 0, 5), Tx('transfer', 0, 1, 500), Tx('transfer', 1, 0, 100)]) == Batch([1000 - 505 + 100, 500 - 101], [0, 1])",
              "apply_all([1000, 0], [Tx('transfer', 0, 1, 300), Tx('transfer', 1, 0, 200), Tx('transfer', 0, 1, 201)]) == Batch([1000 - 303 + 200, 300 - 202], [2])"])
def apply_all(balances: list[int], txs: list[Tx]) -> Batch:
    cur = list(balances)
    sent = [0] * len(balances)
    failed: list[int] = []
    for i, t in enumerate(txs):
        r = apply(cur, t.kind, t.src, t.dst, t.amount)
        if isinstance(r, str):
            failed.append(i)
            continue
        if t.kind != "deposit":
            if sent[t.src] + t.amount > SEND_LIMIT:
                failed.append(i)
                continue
            sent[t.src] += t.amount
        cur = r
    return Batch(cur, failed)
