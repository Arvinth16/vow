"""A calendar of half-open bookings sorted by start. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass


BUFFER = 10
DAY = 1440
MAX_LEN = 1440
MAX_PER_DAY = 8


@dataclass(frozen=True)
class Booking:
    start: int
    end: int


def book(cal: list[Booking], start: int, end: int) -> list[Booking] | str:
    if start >= end or start < 0:
        return "err:range"
    if end - start > MAX_LEN:
        return "err:long"
    for b in cal:
        if start < b.end + BUFFER and b.start < end + BUFFER:
            return "err:overlap"
    day = start // DAY
    if sum(1 for b in cal if b.start // DAY == day) >= MAX_PER_DAY:
        return "err:full"
    return sorted([*cal, Booking(start, end)], key=lambda b: b.start)


def cancel(cal: list[Booking], start: int) -> list[Booking] | str:
    for i, b in enumerate(cal):
        if b.start == start:
            return cal[:i] + cal[i + 1:]
    return "err:missing"
