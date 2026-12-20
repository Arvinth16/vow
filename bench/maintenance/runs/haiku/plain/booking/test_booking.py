from booking import Booking, book, cancel


def test_book_keeps_order():
    cal = book([], 100, 200)
    cal = book(cal, 0, 50)
    assert cal == [Booking(0, 50), Booking(100, 200)]


def test_touching_is_not_enough_overlap_is_not():
    cal = [Booking(0, 10)]
    assert book(cal, 10, 20) == "err:overlap"
    assert book(cal, 5, 15) == "err:overlap"


def test_buffer_gap_of_exactly_10_is_fine():
    cal = [Booking(0, 10)]
    assert book(cal, 20, 30) == [Booking(0, 10), Booking(20, 30)]
    assert book([Booking(20, 30)], 0, 10) == [Booking(0, 10), Booking(20, 30)]


def test_buffer_gap_under_10_is_rejected_on_both_sides():
    assert book([Booking(0, 10)], 19, 30) == "err:overlap"
    assert book([Booking(20, 30)], 5, 15) == "err:overlap"


def test_range():
    assert book([], 5, 5) == "err:range"
    assert book([], -1, 5) == "err:range"


def test_cancel_removes_booking_starting_at_start():
    cal = [Booking(0, 50), Booking(100, 200)]
    assert cancel(cal, 100) == [Booking(0, 50)]
    assert cancel(cal, 0) == [Booking(100, 200)]


def test_cancel_missing():
    assert cancel([Booking(0, 50)], 10) == "err:missing"
    assert cancel([], 0) == "err:missing"


def test_cancel_only_matches_start_not_inside_booking():
    assert cancel([Booking(0, 50)], 25) == "err:missing"


def test_cancel_frees_slot_for_rebooking():
    cal = book([], 0, 50)
    cal = cancel(cal, 0)
    assert book(cal, 0, 50) == [Booking(0, 50)]


def test_long_booking_limit():
    assert book([], 0, 1440) == [Booking(0, 1440)]
    assert book([], 0, 1441) == "err:long"


def test_range_checked_before_long():
    assert book([], -5, 2000) == "err:range"


def _eight_on_day_zero():
    cal = []
    for i in range(8):
        cal = book(cal, i * 100, i * 100 + 10)
        assert isinstance(cal, list)
    return cal


def test_ninth_booking_on_same_day_is_full():
    cal = _eight_on_day_zero()
    assert len(cal) == 8
    assert book(cal, 800, 810) == "err:full"


def test_day_limit_is_per_start_day():
    # Eight bookings on day 0 leave day 1 open.
    cal = _eight_on_day_zero()
    assert book(cal, 1440, 1450) == [*cal, Booking(1440, 1450)]


def test_booking_spanning_midnight_counts_for_its_start_day():
    cal = []
    for i in range(7):
        cal = book(cal, i * 100, i * 100 + 10)
    # 8th booking starts on day 0 (minute 1400) and ends on day 1; it counts for day 0.
    cal = book(cal, 1400, 1500)
    assert isinstance(cal, list) and len(cal) == 8
    assert book(cal, 1200, 1210) == "err:full"


def test_error_order_overlap_before_full():
    cal = _eight_on_day_zero()
    assert book(cal, 0, 5) == "err:overlap"


def test_error_order_long_before_full():
    cal = _eight_on_day_zero()
    assert book(cal, 900, 900 + 1441) == "err:long"
