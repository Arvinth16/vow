from ledger import Batch, Tx, apply, apply_all, withdrawal_fee


def test_deposit_and_withdraw():
    assert apply([100, 5], "deposit", 1, 0, 20) == [100, 25]
    assert apply([100, 5], "withdraw", 0, 0, 40) == [59, 5]


def test_withdrawal_fee_brackets():
    assert withdrawal_fee(1) == 1
    assert withdrawal_fee(100) == 1
    assert withdrawal_fee(101) == 2
    assert withdrawal_fee(200) == 2
    assert withdrawal_fee(201) == 3


def test_withdrawal_charges_fee_from_same_account():
    assert apply([200], "withdraw", 0, 0, 100) == [99]
    assert apply([200], "withdraw", 0, 0, 101) == [97]


def test_withdrawal_funds_must_cover_fee():
    assert apply([100], "withdraw", 0, 0, 100) == "err:funds"
    assert apply([101], "withdraw", 0, 0, 100) == [0]
    assert apply([101], "withdraw", 0, 0, 101) == "err:funds"


def test_deposit_is_free():
    assert apply([0], "deposit", 0, 0, 100) == [100]


def test_transfer_moves_amount_and_sender_pays_fee():
    assert apply([200, 5], "transfer", 0, 1, 100) == [99, 105]
    assert apply([300, 5], "transfer", 0, 1, 101) == [197, 106]


def test_transfer_funds_must_cover_amount_plus_fee():
    assert apply([100, 0], "transfer", 0, 1, 100) == "err:funds"
    assert apply([101, 0], "transfer", 0, 1, 100) == [0, 100]


def test_transfer_errors():
    assert apply([100, 5], "transfer", 0, 2, 5) == "err:account"
    assert apply([100, 5], "transfer", 5, 1, 5) == "err:account"
    assert apply([100, 5], "transfer", 1, 1, 5) == "err:same"
    assert apply([100, 5], "transfer", 0, 1, 0) == "err:amount"
    assert apply([100, 5], "transfer", 0, 1, 1000) == "err:funds"


def test_error_order_with_same():
    # same comes after account and before funds
    assert apply([0], "transfer", 0, 0, 5) == "err:same"
    assert apply([0], "transfer", 0, 0, 0) == "err:amount"
    assert apply([0], "transfer", 0, 9, 5) == "err:account"


def test_deposit_ignores_dst():
    assert apply([100, 5], "deposit", 0, 99, 10) == [110, 5]


def test_errors_in_order():
    assert apply([100], "withdraw", 0, 0, 0) == "err:amount"
    assert apply([100], "refund", 0, 0, 5) == "err:kind"
    assert apply([100], "deposit", 3, 0, 5) == "err:account"
    assert apply([100], "withdraw", 0, 0, 101) == "err:funds"


def test_inputs_unchanged():
    b = [10]
    apply(b, "deposit", 0, 0, 5)
    assert b == [10]


def test_apply_all_in_order_and_skips_rejected():
    txs = [
        Tx("deposit", 0, 0, 50),     # ok -> 150
        Tx("refund", 0, 0, 5),       # err:kind, skipped
        Tx("withdraw", 1, 0, 10),    # err:funds (balance 5), skipped
        Tx("transfer", 0, 1, 100),   # sender 150 -> 49 (100 + fee 1), receiver 5 -> 105
    ]
    assert apply_all([100, 5], txs) == Batch(balances=[49, 105], failed=[1, 2])


def test_apply_all_does_not_mutate_input():
    b = [100, 5]
    apply_all(b, [Tx("withdraw", 0, 0, 10)])
    assert b == [100, 5]


def test_apply_all_empty():
    assert apply_all([7], []) == Batch(balances=[7], failed=[])


def test_send_limit_exact_500_allowed_501_skipped():
    b = apply_all([10_000, 0], [Tx("withdraw", 0, 0, 500)])
    assert b == Batch(balances=[10_000 - 500 - 5, 0], failed=[])
    b = apply_all([10_000, 0], [Tx("withdraw", 0, 0, 300), Tx("withdraw", 0, 0, 201)])
    assert b.failed == [1]
    assert b.balances == [10_000 - 300 - 3, 0]


def test_send_limit_counts_withdrawals_and_transfers_together():
    txs = [
        Tx("withdraw", 0, 0, 200),     # outflow 200, fee 2
        Tx("transfer", 0, 1, 250),     # outflow 450, fee 3
        Tx("transfer", 0, 1, 51),      # would be 501 -> skipped
        Tx("withdraw", 0, 0, 50),      # outflow 500, fee 1, allowed
    ]
    b = apply_all([10_000, 0], txs)
    assert b.failed == [2]
    assert b.balances == [10_000 - 202 - 253 - 51, 250]


def test_skipped_transactions_do_not_count_toward_limit():
    txs = [
        Tx("withdraw", 0, 0, 1_000_000),  # funds error: skipped, not counted
        Tx("withdraw", 0, 0, 500),        # outflow 500 allowed
    ]
    b = apply_all([1_000, 0], txs)
    assert b == Batch(balances=[1_000 - 505, 0], failed=[0])


def test_deposits_do_not_count_toward_limit():
    txs = [Tx("deposit", 0, 0, 600), Tx("withdraw", 0, 0, 500)]
    b = apply_all([0, 0], txs)
    assert b == Batch(balances=[600 - 505, 0], failed=[])


def test_limit_is_per_sender_and_receipts_do_not_count():
    txs = [
        Tx("transfer", 0, 1, 400),  # acct 0 outflow 400, acct 1 receives 400
        Tx("transfer", 1, 0, 400),  # acct 1 outflow 400 (receipts do not count)
        Tx("transfer", 1, 0, 100),  # acct 1 outflow 500, allowed
        Tx("transfer", 1, 0, 1),    # acct 1 would be 501 -> skipped
        Tx("transfer", 0, 1, 100),  # acct 0 outflow 500, allowed
    ]
    b = apply_all([10_000, 10_000], txs)
    assert b.failed == [3]
    assert b.balances == [9995, 9995]
