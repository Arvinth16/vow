# process_ledger

`process_ledger(events: list[str]) -> list[str]`

Run a list of bank events in order and return one result line per event, followed by the final balances.

Each event is split on single space characters (so two spaces in a row make an empty token). The commands are, with exact lowercase names:

- `open NAME AMOUNT`: create account NAME with that starting balance.
- `deposit NAME AMOUNT` and `withdraw NAME AMOUNT`.
- `transfer FROM TO AMOUNT`: move money from one account to another.
- `close NAME`: close an account.

AMOUNT must be one or more ASCII digits with a value of at least 1 (leading zeros are allowed, so `007` means 7). An event with an unknown command, the wrong number of tokens, or an invalid AMOUNT produces `"error: malformed"` and changes nothing.

Otherwise the result is `"ok"` (and the change is applied) unless one of these errors applies, checked in this order for each command:

- open: `"error: exists"` if NAME is currently open or has ever been closed (names can't be reused).
- deposit / withdraw: `"error: closed"` if NAME has been closed; `"error: unknown"` if NAME was never opened; for withdraw, `"error: insufficient"` if the balance is less than AMOUNT (balances never go negative).
- transfer: `"error: unknown"` if FROM or TO was never opened; then `"error: closed"` if FROM or TO has been closed; then `"error: self"` if FROM equals TO; then `"error: insufficient"` if FROM's balance is less than AMOUNT.
- close: `"error: closed"` if already closed; `"error: unknown"` if never opened; `"error: nonzero"` if the balance is not 0.

After the per-event lines, append one line `"NAME=BALANCE"` for every account that is open at the end, sorted by NAME in ordinary string order.

Example: `process_ledger(["open alice 100", "withdraw alice 30", "transfer alice bob 5", "open bob 1", "transfer alice bob 20", "close bob"]) == ["ok", "ok", "error: unknown", "ok", "ok", "error: nonzero", "alice=50", "bob=21"]`.
