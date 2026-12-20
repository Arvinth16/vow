from pricing import Line, total


def test_no_code():
    assert total([Line(250, 2), Line(99, 1)], "") == 1098


def test_ten_rounds_down():
    assert total([Line(999, 1)], "TEN") == 1399


def test_errors():
    assert total([Line(-1, 1)], "") == "err:line"
    assert total([Line(1, 0)], "SAVE") == "err:line"
    assert total([Line(1, 1)], "SAVE") == "err:code"


def test_bulk_threshold_and_rounding():
    assert total([Line(1, 9)], "BULK") == 508
    assert total([Line(1, 10)], "BULK") == 508
    assert total([Line(1, 50)], "BULK") == 546


def test_bulk_is_per_line():
    assert total([Line(100, 10), Line(100, 9)], "BULK") == 2349


def test_bulk_rounds_each_line():
    # two lines of 50 cents: each 2.5 rounds up to 3, so discount 6 not 5
    assert total([Line(1, 50), Line(1, 50)], "BULK") == 593


def test_discount_capped_at_5000():
    assert total([Line(60000, 1)], "TEN") == 55000
    assert total([Line(2000, 100)], "BULK") == 195000


def test_discount_at_cap_not_reduced():
    assert total([Line(1000, 100)], "BULK") == 95000


def test_shipping_threshold():
    assert total([Line(5500, 1)], "TEN") == 5449
    assert total([Line(6000, 1)], "TEN") == 5400
    assert total([Line(5000, 1)], "") == 5000


def test_empty_cart_is_free():
    assert total([], "") == 0
    assert total([], "BULK") == 0
