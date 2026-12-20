from ledger import apply


def test_deposit_and_withdraw():
    assert apply([100, 5], "deposit", 1, 0, 20) == [100, 25]
    assert apply([100, 5], "withdraw", 0, 0, 40) == [60, 5]


def test_errors_in_order():
    assert apply([100], "withdraw", 0, 0, 0) == "err:amount"
    assert apply([100], "refund", 0, 0, 5) == "err:kind"
    assert apply([100], "deposit", 3, 0, 5) == "err:account"
    assert apply([100], "withdraw", 0, 0, 101) == "err:funds"


def test_inputs_unchanged():
    b = [10]
    apply(b, "deposit", 0, 0, 5)
    assert b == [10]
