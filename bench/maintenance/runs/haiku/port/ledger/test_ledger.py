from ledger import Batch, Tx, apply, apply_all


def test_deposit_and_withdraw():
    assert apply([100, 5], "deposit", 1, 0, 20) == [100, 25]
    assert apply([100, 5], "withdraw", 0, 0, 40) == [59, 5]


def test_withdraw_fee():
    assert apply([200], "withdraw", 0, 0, 1) == [198]
    assert apply([200], "withdraw", 0, 0, 100) == [99]
    assert apply([200], "withdraw", 0, 0, 101) == [97]
    assert apply([200], "withdraw", 0, 0, 199) == "err:funds"
    assert apply([200], "withdraw", 0, 0, 198) == [0]
    assert apply([5, 100], "withdraw", 1, 0, 40) == [5, 59]
    assert apply([100, 5], "withdraw", 1, 0, 5) == "err:funds"


def test_transfer():
    assert apply([100, 5], "transfer", 0, 1, 40) == [59, 45]
    assert apply([101, 5], "transfer", 0, 1, 100) == [0, 105]
    assert apply([100, 5], "transfer", 0, 1, 100) == "err:funds"
    assert apply([100, 5], "transfer", 1, 0, 5) == "err:funds"


def test_transfer_errors():
    assert apply([100, 5], "transfer", 0, 0, 5) == "err:same"
    assert apply([0], "transfer", 0, 0, 5) == "err:same"
    assert apply([0, 5], "transfer", 3, 3, 5) == "err:account"
    assert apply([100, 5], "transfer", 0, 2, 5) == "err:account"
    assert apply([100, 5], "transfer", 0, -1, 5) == "err:account"
    assert apply([100, 5], "transfer", 5, 1, 5) == "err:account"
    assert apply([100, 5], "transfer", 0, 1, 0) == "err:amount"


def test_errors_in_order():
    assert apply([100], "withdraw", 0, 0, 0) == "err:amount"
    assert apply([100], "refund", 0, 0, 5) == "err:kind"
    assert apply([100], "deposit", 3, 0, 5) == "err:account"
    assert apply([100], "withdraw", 0, 0, 101) == "err:funds"


def test_batch_applies_in_order_and_records_failures():
    assert apply_all([100, 5], [Tx("withdraw", 0, 0, 40)]) == Batch([59, 5], [])
    assert apply_all([10], [Tx("withdraw", 0, 0, 100), Tx("refund", 0, 0, 1), Tx("withdraw", 0, 0, 5)]) == Batch([4], [0, 1])
    assert apply_all([7], []) == Batch([7], [])


def test_batch_send_limit():
    assert apply_all([1000], [Tx("withdraw", 0, 0, 300), Tx("withdraw", 0, 0, 200), Tx("withdraw", 0, 0, 1)]) == Batch([495], [2])
    assert apply_all([1000], [Tx("withdraw", 0, 0, 501), Tx("withdraw", 0, 0, 500)]) == Batch([495], [0])
    assert apply_all([0], [Tx("deposit", 0, 0, 600), Tx("withdraw", 0, 0, 500)]) == Batch([95], [])
    assert apply_all([1000, 0], [Tx("transfer", 0, 1, 400), Tx("transfer", 0, 1, 101)]) == Batch([596, 400], [1])


def test_inputs_unchanged():
    b = [10]
    apply(b, "deposit", 0, 0, 5)
    assert b == [10]
    txs = [Tx("deposit", 0, 0, 5)]
    apply_all(b, txs)
    assert b == [10] and txs == [Tx("deposit", 0, 0, 5)]
