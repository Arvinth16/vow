# ledger

Account balances in cents live in a list indexed by account number. All functions are pure: they return a
new value and never change their inputs.

`apply(balances, kind, src, dst, amount)` applies one transaction and returns the new balances, or an error.

- `kind` is `"deposit"` (add `amount` to account `src`) or `"withdraw"` (take `amount` from account `src`).
  `dst` is not used by these kinds.
- Errors, checked in this order: `amount` (amount <= 0), `kind` (unknown kind), `account` (src is not a valid
  index), `funds` (a withdrawal larger than the balance).

Python returns errors as the string `"err:<code>"` (e.g. `"err:funds"`); Vow returns `Err("<code>")`.
