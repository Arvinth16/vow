# Change requests (apply in order)

1. **Withdrawal fee.** Withdrawals now cost a fee of 1% of the amount, rounded up to the next cent, minimum
   1 cent (so 1..100 costs 1, 101..200 costs 2). The fee comes out of the same account. A withdrawal fails
   with `funds` unless the balance covers amount + fee. Deposits stay free.

2. **Transfers.** Add kind `"transfer"`: move `amount` from account `src` to account `dst`. The sender pays
   the withdrawal fee on top; the receiver gets the full amount. `dst` must be a valid account (`account`
   error), and `src == dst` fails with the new error `same`. Error order is now: `amount`, `kind`,
   `account`, `same`, `funds`.

3. **Batches with a limit.** Add `apply_all(balances, txs)` with
   `Tx(kind: str, src: int, dst: int, amount: int)` and result `Batch(balances: list[int], failed: list[int])`
   (dataclasses in Python, structs in Vow, with exactly these names and fields). It applies the transactions
   in order. A transaction that `apply` rejects is skipped and its index is added to `failed`. New rule for
   batches only: across one batch, each account may send at most 500 cents in total (withdrawals plus
   transfers out, counting amounts, not fees). A transaction that would take an account over the limit is
   skipped and recorded in `failed`. Skipped transactions do not count toward the limit.
