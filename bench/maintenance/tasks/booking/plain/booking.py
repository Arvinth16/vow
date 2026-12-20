"""A calendar of half-open bookings sorted by start. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Booking:
    start: int
    end: int


def book(cal: list[Booking], start: int, end: int) -> list[Booking] | str:
    if start >= end or start < 0:
        return "err:range"
    for b in cal:
        if start < b.end and b.start < end:
            return "err:overlap"
    return sorted([*cal, Booking(start, end)], key=lambda b: b.start)
