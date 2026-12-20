from booking import Booking, book


def test_book_keeps_order():
    cal = book([], 100, 200)
    cal = book(cal, 0, 50)
    assert cal == [Booking(0, 50), Booking(100, 200)]


def test_touching_is_fine_overlap_is_not():
    cal = [Booking(0, 10)]
    assert book(cal, 10, 20) == [Booking(0, 10), Booking(10, 20)]
    assert book(cal, 5, 15) == "err:overlap"


def test_range():
    assert book([], 5, 5) == "err:range"
    assert book([], -1, 5) == "err:range"
