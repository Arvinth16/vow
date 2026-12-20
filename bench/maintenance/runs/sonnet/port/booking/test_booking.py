from booking import Booking, book, cancel


def test_book_keeps_order():
    cal = book([], 100, 200)
    cal = book(cal, 0, 50)
    assert cal == [Booking(0, 50), Booking(100, 200)]


def test_touching_is_fine_overlap_is_not():
    cal = [Booking(0, 10)]
    assert book(cal, 20, 30) == [Booking(0, 10), Booking(20, 30)]
    assert book(cal, 10, 20) == "err:overlap"
    assert book(cal, 5, 15) == "err:overlap"


def test_buffer_both_sides():
    assert book([Booking(0, 10)], 19, 30) == "err:overlap"
    assert book([Booking(20, 30)], 0, 11) == "err:overlap"
    assert book([Booking(20, 30)], 0, 10) == [Booking(0, 10), Booking(20, 30)]


def test_range():
    assert book([], 5, 5) == "err:range"
    assert book([], -1, 5) == "err:range"


def test_cancel():
    cal = [Booking(0, 10), Booking(20, 30), Booking(40, 50)]
    assert cancel(cal, 20) == [Booking(0, 10), Booking(40, 50)]
    assert cancel(cal, 0) == [Booking(20, 30), Booking(40, 50)]
    assert cancel(cal, 21) == "err:missing"
    assert cancel([], 0) == "err:missing"
    assert cal == [Booking(0, 10), Booking(20, 30), Booking(40, 50)]


FULL = [Booking(i * 100, i * 100 + 10) for i in range(8)]


def test_long():
    assert book([], 0, 1440) == [Booking(0, 1440)]
    assert book([], 0, 1441) == "err:long"
    assert book([], 5, 5) == "err:range"
    assert book([], -5, 2000) == "err:range"
    assert book([Booking(0, 10)], 5, 2000) == "err:long"


def test_full_day():
    assert book(FULL, 900, 910) == "err:full"
    assert book(FULL, 1439, 1449) == "err:full"
    assert book(FULL, 0, 10) == "err:overlap"
    assert book(FULL, 1440, 1450) == [*FULL, Booking(1440, 1450)]
    assert len(book(FULL[:7], 900, 910)) == 8
