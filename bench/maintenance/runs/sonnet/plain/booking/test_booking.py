from booking import Booking, book


def test_book_keeps_order():
    cal = book([], 100, 200)
    cal = book(cal, 0, 50)
    assert cal == [Booking(0, 50), Booking(100, 200)]


def test_touching_is_fine_overlap_is_not():
    cal = [Booking(0, 10)]
    assert book(cal, 20, 30) == [Booking(0, 10), Booking(20, 30)]
    assert book(cal, 5, 15) == "err:overlap"


def test_range():
    assert book([], 5, 5) == "err:range"
    assert book([], -1, 5) == "err:range"


def test_buffer():
    cal = [Booking(100, 200)]
    assert book(cal, 210, 300) == [Booking(100, 200), Booking(210, 300)]
    assert book(cal, 209, 300) == "err:overlap"
    assert book(cal, 200, 300) == "err:overlap"
    assert book(cal, 0, 90) == [Booking(0, 90), Booking(100, 200)]
    assert book(cal, 0, 91) == "err:overlap"


def test_cancel():
    from booking import cancel
    cal = [Booking(0, 10), Booking(100, 200)]
    assert cancel(cal, 100) == [Booking(0, 10)]
    assert cal == [Booking(0, 10), Booking(100, 200)]
    assert cancel(cal, 5) == "err:missing"
    assert cancel([], 0) == "err:missing"


def test_long():
    assert book([], 0, 1440) == [Booking(0, 1440)]
    assert book([], 0, 1441) == "err:long"
    assert book([Booking(0, 10)], 5, 5000) == "err:long"
    assert book([], 5, 5) == "err:range"


def _day(n, day=0):
    return [Booking(day * 1440 + i * 20, day * 1440 + i * 20 + 10) for i in range(n)]


def test_full():
    cal = _day(8)
    assert book(cal, 500, 510) == "err:full"
    assert book(_day(7), 500, 510) is not None and len(book(_day(7), 500, 510)) == 8
    # overlap is checked before full
    assert book(cal, 0, 10) == "err:overlap"
    # other day unaffected; counted by start day
    assert len(book(cal, 1440, 1450)) == 9
    # booking starting on day 0 but ending on day 1 counts for day 0
    assert book(cal, 1400, 1500) == "err:full"
    # cancel frees a slot
    from booking import cancel
    assert len(book(cancel(cal, 0), 500, 510)) == 8
