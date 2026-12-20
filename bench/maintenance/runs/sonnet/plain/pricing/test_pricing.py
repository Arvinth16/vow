from pricing import Line, total


def test_no_code():
    assert total([Line(250, 2), Line(99, 1)], "") == 599 + 499


def test_ten_rounds_down():
    assert total([Line(999, 1)], "TEN") == 900 + 499
    assert total([Line(9999, 1)], "TEN") == 9999 - 999


def test_errors():
    assert total([Line(-1, 1)], "") == "err:line"
    assert total([Line(1, 0)], "SAVE") == "err:line"
    assert total([Line(1, 1)], "SAVE") == "err:code"
    assert total([], "SAVE") == "err:code"


def test_bulk_per_line_half_up():
    # 10 * 5 = 50 cents -> 2.5 -> 3
    assert total([Line(5, 10)], "BULK") == 47 + 499
    # 10 * 1 = 10 -> 0.5 -> 1
    assert total([Line(1, 10)], "BULK") == 9 + 499
    # 10*3=30 -> 1.5 -> 2 ; 9 * 1000 no discount
    assert total([Line(3, 10), Line(1000, 9)], "BULK") == 28 + 9000
    # per-line rounding: two lines of 2.5 -> 3 each (6), not 5
    assert total([Line(5, 10), Line(5, 10)], "BULK") == 100 - 6 + 499
    # 10*4=40 -> 2.0 exact
    assert total([Line(4, 10)], "BULK") == 38 + 499


def test_bulk_below_threshold_no_discount():
    assert total([Line(1000, 9)], "BULK") == 9000


def test_cap_5000():
    assert total([Line(100000, 1)], "TEN") == 100000 - 5000
    assert total([Line(100000, 10)], "BULK") == 1000000 - 5000


def test_cap_not_hit_exactly():
    assert total([Line(50000, 1)], "TEN") == 45000


def test_shipping_threshold():
    assert total([Line(4501, 1)], "") == 4501 + 499
    assert total([Line(5000, 1)], "") == 5000
    assert total([Line(4999, 1)], "") == 4999 + 499
    # threshold applies after discount: 5500 - 550 = 4950 -> ships
    assert total([Line(5500, 1)], "TEN") == 4950 + 499


def test_empty_cart():
    assert total([], "") == 0
    assert total([], "TEN") == 0
    assert total([], "BULK") == 0


def test_zero_priced_nonempty_cart_ships():
    assert total([Line(0, 1)], "") == 499
