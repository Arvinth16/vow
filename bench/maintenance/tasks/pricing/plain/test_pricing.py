from pricing import Line, total


def test_no_code():
    assert total([Line(250, 2), Line(99, 1)], "") == 599


def test_ten_rounds_down():
    assert total([Line(999, 1)], "TEN") == 900


def test_errors():
    assert total([Line(-1, 1)], "") == "err:line"
    assert total([Line(1, 0)], "SAVE") == "err:line"
    assert total([Line(1, 1)], "SAVE") == "err:code"
