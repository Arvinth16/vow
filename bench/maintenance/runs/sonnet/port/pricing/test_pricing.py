from pricing import Line, total


def test_no_code():
    assert total([Line(250, 2), Line(99, 1)], "") == 599 + 499


def test_ten_rounds_down():
    assert total([Line(999, 1)], "TEN") == 900 + 499
    assert total([Line(10000, 1)], "TEN") == 9000


def test_errors():
    assert total([Line(-1, 1)], "") == "err:line"
    assert total([Line(1, 0)], "SAVE") == "err:line"
    assert total([Line(1, 1)], "SAVE") == "err:code"
    assert total([], "SAVE") == "err:code"


def test_bulk_per_line_half_up():
    assert total([Line(5, 10), Line(100, 9)], "BULK") == 947 + 499
    assert total([Line(1, 10)], "BULK") == 9 + 499
    assert total([Line(1, 50)], "BULK") == 47 + 499  # 2.5 -> 3
    assert total([Line(1000, 9)], "BULK") == 9000
    assert total([Line(1000, 10)], "BULK") == 9500
    assert total([Line(1, 1)], "BULK") == 1 + 499


def test_zero_price_is_valid():
    assert total([Line(0, 1)], "") == 499


def test_discount_cap():
    assert total([Line(100000, 1)], "TEN") == 95000
    assert total([Line(50000, 1)], "TEN") == 45000
    assert total([Line(100000, 10)], "BULK") == 995000
    assert total([Line(4000, 10)], "BULK") == 38000


def test_shipping_threshold():
    assert total([], "") == 0
    assert total([], "TEN") == 0
    assert total([Line(4999, 1)], "") == 5498
    assert total([Line(5000, 1)], "") == 5000
    assert total([Line(5555, 1)], "TEN") == 5000  # net exactly 5000: free
    assert total([Line(5500, 1)], "TEN") == 5449  # net 4950: shipping
