from pricing import Line, total


def test_no_code():
    # subtotal 599 < 5000 -> +499 shipping
    assert total([Line(250, 2), Line(99, 1)], "") == 599 + 499


def test_ten_rounds_down():
    # 999 - 99 = 900 -> +499 shipping
    assert total([Line(999, 1)], "TEN") == 900 + 499


def test_bulk_takes_5_percent_off_lines_with_qty_10_or_more():
    # line 1: 100 * 10 = 1000 -> 50 off; line 2: qty 9 -> no discount
    assert total([Line(100, 10), Line(100, 9)], "BULK") == 1850 + 499


def test_bulk_no_discount_below_10():
    assert total([Line(500, 9)], "BULK") == 4500 + 499


def test_bulk_rounds_half_up_per_line():
    # 5 * 10 = 50 cents -> 2.5 cents off -> rounds up to 3 -> 47 + shipping
    assert total([Line(5, 10)], "BULK") == 47 + 499
    # 1 * 10 = 10 cents -> 0.5 cents off -> rounds up to 1 -> 9 + shipping
    assert total([Line(1, 10)], "BULK") == 9 + 499


def test_bulk_is_per_line_not_on_whole_cart():
    # each line: 2.5 cents off rounds to 3 -> 6 off; whole cart 5% of 100 would be 5
    assert total([Line(5, 10), Line(5, 10)], "BULK") == 94 + 499


def test_ten_discount_capped_at_5000():
    # 10% of 100000 is 10000 -> capped at 5000 -> 95000, free shipping
    assert total([Line(100000, 1)], "TEN") == 95000


def test_bulk_discount_capped_at_5000_on_total():
    # per-line BULK discounts sum to 30000 -> capped at 5000 -> 595000, free shipping
    assert total([Line(60000, 10)], "BULK") == 600000 - 5000


def test_cap_does_not_touch_small_discounts():
    assert total([Line(999, 1)], "TEN") == 900 + 499


def test_discount_never_exceeds_subtotal():
    # subtotal 0 -> discount 0; price 0 is under 5000 so shipping applies
    assert total([Line(0, 10)], "BULK") == 499
    assert total([Line(0, 1)], "TEN") == 499


def test_shipping_threshold_is_inclusive_free_at_5000():
    assert total([Line(4999, 1)], "") == 4999 + 499
    assert total([Line(5000, 1)], "") == 5000


def test_empty_cart_costs_zero():
    assert total([], "") == 0
    assert total([], "TEN") == 0
    assert total([], "BULK") == 0


def test_empty_cart_still_checks_code():
    assert total([], "SAVE") == "err:code"


def test_errors():
    assert total([Line(-1, 1)], "") == "err:line"
    assert total([Line(1, 0)], "SAVE") == "err:line"
    assert total([Line(1, 1)], "SAVE") == "err:code"
    assert total([Line(1, 10)], "bulk") == "err:code"
