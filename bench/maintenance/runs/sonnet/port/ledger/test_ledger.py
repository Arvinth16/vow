from ledger import apply


def test_deposit_and_withdraw():
    assert apply([100, 5], "deposit", 1, 0, 20) == [100, 25]
    assert apply([100, 5], "withdraw", 0, 0, 40) == [59, 5]


def test_errors_in_order():
    assert apply([100], "withdraw", 0, 0, 0) == "err:amount"
    assert apply([100], "refund", 0, 0, 5) == "err:kind"
    assert apply([100], "deposit", 3, 0, 5) == "err:account"
    assert apply([100], "withdraw", 0, 0, 101) == "err:funds"


def test_inputs_unchanged():
    b = [10]
    apply(b, "deposit", 0, 0, 5)
    assert b == [10]


def test_withdraw_fee():
    from ledger import fee
    assert [fee(a) for a in (1, 100, 101, 200, 201)] == [1, 1, 2, 2, 3]
    assert apply([100, 5], "withdraw", 0, 0, 40) == [59, 5]
    assert apply([100], "withdraw", 0, 0, 99) == [0]
    assert apply([100], "withdraw", 0, 0, 100) == "err:funds"
    assert apply([103], "withdraw", 0, 0, 101) == [0]
    assert apply([101], "withdraw", 0, 0, 101) == "err:funds"


def test_transfer():
    assert apply([100, 5, 7], "transfer", 0, 2, 50) == [49, 5, 57]
    assert apply([51, 5], "transfer", 0, 1, 50) == [0, 55]
    assert apply([50, 5], "transfer", 0, 1, 50) == "err:funds"
    assert apply([100, 5], "transfer", 0, 2, 5) == "err:account"
    assert apply([100, 5], "transfer", 0, -1, 5) == "err:account"
    assert apply([100, 5], "transfer", 1, 1, 5) == "err:same"
    assert apply([100, 5], "transfer", 5, 5, 5) == "err:account"
    assert apply([5], "transfer", 0, 0, 500) == "err:same"
    b = [100, 5]
    apply(b, "transfer", 0, 1, 5)
    assert b == [100, 5]


def test_apply_all_limit():
    from ledger import Batch, Tx, apply_all
    assert apply_all([100], []) == Batch([100], [])
    txs = [Tx("withdraw", 0, 0, 300), Tx("transfer", 0, 1, 200), Tx("withdraw", 0, 0, 1)]
    assert apply_all([1000, 0], txs) == Batch([1000 - 303 - 202, 200], [2])
    # rejected / skipped transactions don't count toward the limit; exactly 500 is allowed
    txs = [Tx("withdraw", 0, 0, 501), Tx("withdraw", 0, 0, 500)]
    assert apply_all([1000, 0], txs) == Batch([495, 0], [0])
    txs = [Tx("withdraw", 0, 0, 20), Tx("withdraw", 1, 1, 500), Tx("withdraw", 0, 0, 5)]
    assert apply_all([10, 1000], txs) == Batch([4, 495], [0])
    # deposits are not limited and the receiver of a transfer is not charged
    txs = [Tx("deposit", 0, 0, 900), Tx("deposit", 0, 0, 900), Tx("withdraw", 0, 0, 500)]
    assert apply_all([1000, 0], txs) == Batch([2295, 0], [])
    txs = [Tx("refund", 0, 0, 5), Tx("transfer", 0, 0, 5), Tx("transfer", 0, 1, 500), Tx("transfer", 1, 0, 100)]
    assert apply_all([1000, 0], txs) == Batch([595, 399], [0, 1])
    b = [1000, 0]
    apply_all(b, [Tx("withdraw", 0, 0, 5)])
    assert b == [1000, 0]
