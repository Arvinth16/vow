from booking import Booking, book, cancel


def test_book_keeps_order():
    cal = book([], 100, 200)
    cal = book(cal, 0, 50)
    assert cal == [Booking(0, 50), Booking(100, 200)]


def test_buffer_is_ten_minutes_on_each_side():
    cal = [Booking(0, 10)]
    assert book(cal, 20, 30) == [Booking(0, 10), Booking(20, 30)]
    assert book(cal, 19, 30) == "err:overlap"
    assert book(cal, 10, 20) == "err:overlap"
    assert book(cal, 5, 15) == "err:overlap"


def test_buffer_before_an_existing_booking():
    cal = [Booking(30, 40)]
    assert book(cal, 0, 20) == [Booking(0, 20), Booking(30, 40)]
    assert book(cal, 0, 21) == "err:overlap"


def test_range():
    assert book([], 5, 5) == "err:range"
    assert book([], -1, 5) == "err:range"


def test_cancel_removes_the_booking_starting_there():
    cal = [Booking(0, 10), Booking(20, 30)]
    assert cancel(cal, 0) == [Booking(20, 30)]
    assert cancel(cal, 20) == [Booking(0, 10)]


def test_cancel_missing():
    assert cancel([Booking(0, 10)], 5) == "err:missing"
    assert cancel([], 0) == "err:missing"


def test_cancel_frees_the_buffer_again():
    cal = cancel([Booking(0, 10), Booking(20, 30)], 20)
    assert book([Booking(0, 10), Booking(20, 30)], 25, 35) == "err:overlap"
    assert book(cal, 25, 35) == [Booking(0, 10), Booking(25, 35)]


EIGHT = [Booking(0, 10), Booking(20, 30), Booking(40, 50), Booking(60, 70),
         Booking(80, 90), Booking(100, 110), Booking(120, 130), Booking(140, 150)]


def test_long_booking_limit():
    assert book([], 0, 1440) == [Booking(0, 1440)]
    assert book([], 0, 1441) == "err:long"
    assert book([Booking(0, 10)], 0, 1500) == "err:long"


def test_long_is_checked_after_range():
    assert book([], 5, 1 + 1440 * 2) == "err:long"
    assert book([], 10, 5) == "err:range"


def test_eight_per_day_limit():
    assert book(EIGHT, 160, 170) == "err:full"
    assert len(book(EIGHT, 1600, 1610)) == 9


def test_overlap_is_checked_before_full():
    assert book(EIGHT, 5, 15) == "err:overlap"
