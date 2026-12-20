from ledger import Batch, Tx, apply, apply_all


def test_deposit_and_withdraw():
    assert apply([100, 5], "deposit", 1, 0, 20) == [100, 25]
    assert apply([100, 5], "withdraw", 0, 0, 40) == [59, 5]


def test_errors_in_order():
    assert apply([100], "withdraw", 0, 0, 0) == "err:amount"
    assert apply([100], "refund", 0, 0, 5) == "err:kind"
    assert apply([100], "deposit", 3, 0, 5) == "err:account"
    assert apply([100], "withdraw", 0, 0, 100) == "err:funds"


def test_inputs_unchanged():
    b = [10]
    apply(b, "deposit", 0, 0, 5)
    assert b == [10]


def test_withdraw_fee():
    assert apply([1000], "withdraw", 0, 0, 40) == [959]
    assert apply([1000], "withdraw", 0, 0, 100) == [899]
    assert apply([1000], "withdraw", 0, 0, 101) == [897]
    assert apply([1000], "withdraw", 0, 0, 200) == [798]
    assert apply([1000], "withdraw", 0, 0, 201) == [796]
    assert apply([101], "withdraw", 0, 0, 100) == [0]
    assert apply([100], "withdraw", 0, 0, 100) == "err:funds"
    assert apply([100], "deposit", 0, 0, 100) == [200]


def test_transfer():
    assert apply([1000, 5], "transfer", 0, 1, 100) == [899, 105]
    assert apply([1000, 5], "transfer", 1, 0, 100) == "err:funds"
    assert apply([101, 0], "transfer", 0, 1, 100) == [0, 100]
    assert apply([1000, 5], "transfer", 0, 2, 10) == "err:account"
    assert apply([1000, 5], "transfer", 0, -1, 10) == "err:account"
    assert apply([1000, 5], "transfer", 0, 0, 10) == "err:same"
    assert apply([1000, 5], "transfer", 5, 5, 10) == "err:account"
    assert apply([5], "transfer", 0, 0, 10) == "err:same"
    assert apply([5], "transfer", 0, 0, 0) == "err:amount"


def test_transfer_inputs_unchanged():
    b = [1000, 5]
    apply(b, "transfer", 0, 1, 10)
    assert b == [1000, 5]


def test_deposit_ignores_dst():
    assert apply([1], "deposit", 0, 99, 5) == [6]


def test_batch_basic_and_failures():
    b = [1000, 0]
    r = apply_all(b, [Tx("deposit", 1, 0, 50), Tx("bogus", 0, 0, 5), Tx("transfer", 0, 1, 100),
                      Tx("withdraw", 1, 0, 0), Tx("withdraw", 1, 0, 1000)])
    assert r == Batch([899, 150], [1, 3, 4])
    assert r.balances == [899, 150]
    assert b == [1000, 0]


def test_batch_limit():
    r = apply_all([2000], [Tx("withdraw", 0, 0, 300), Tx("withdraw", 0, 0, 201),
                           Tx("withdraw", 0, 0, 200)])
    assert r.failed == [1]
    assert r.balances == [2000 - 303 - 202]


def test_batch_limit_exactly_500_and_transfers_count():
    r = apply_all([2000, 0], [Tx("transfer", 0, 1, 250), Tx("withdraw", 0, 0, 250), Tx("withdraw", 0, 0, 1)])
    assert r.failed == [2]
    assert r.balances == [2000 - 250 - 3 - 250 - 3, 250]


def test_batch_skipped_dont_count_and_per_account():
    r = apply_all([100, 2000], [Tx("withdraw", 0, 0, 400), Tx("withdraw", 1, 0, 400),
                                Tx("withdraw", 0, 0, 50), Tx("deposit", 1, 0, 900), Tx("withdraw", 1, 0, 101)])
    assert r.failed == [0, 4]
    assert r.balances == [100 - 51, 2000 - 404 + 900]


def test_batch_deposits_and_received_unlimited():
    r = apply_all([0, 0], [Tx("deposit", 0, 0, 900), Tx("transfer", 0, 1, 500), Tx("withdraw", 1, 0, 400)])
    assert r.failed == []
