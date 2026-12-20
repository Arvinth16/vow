"""A calendar of half-open bookings sorted by start. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Booking:
    start: int
    end: int


BUFFER = 10  # minutes required between bookings
MAX_DURATION = 1440  # minutes; longest allowed booking
MAX_PER_DAY = 8  # bookings allowed per day, counted by start day
MINUTES_PER_DAY = 1440


def book(cal: list[Booking], start: int, end: int) -> list[Booking] | str:
    if start >= end or start < 0:
        return "err:range"
    if end - start > MAX_DURATION:
        return "err:long"
    for b in cal:
        # Conflict when the gap on either side is less than BUFFER (overlap is a negative gap).
        if start < b.end + BUFFER and b.start < end + BUFFER:
            return "err:overlap"
    day = start // MINUTES_PER_DAY
    if sum(1 for b in cal if b.start // MINUTES_PER_DAY == day) >= MAX_PER_DAY:
        return "err:full"
    return sorted([*cal, Booking(start, end)], key=lambda b: b.start)


def cancel(cal: list[Booking], start: int) -> list[Booking] | str:
    if not any(b.start == start for b in cal):
        return "err:missing"
    return [b for b in cal if b.start != start]
