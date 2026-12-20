"""A calendar of half-open bookings sorted by start. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass

from vow.port import contract


@dataclass(frozen=True)
class Booking:
    start: int
    end: int


@contract(
    requires=["all(cal[i].end <= cal[i + 1].start for i in range(len(cal) - 1))",
              "all(b.start < b.end for b in cal)"],
    ensures=[
        "(0 <= start < end) or result == 'err:range'",
        "isinstance(result, str) or len(result) == len(cal) + 1",
        "isinstance(result, str) or Booking(start, end) in result",
        "isinstance(result, str) or all(b in result for b in cal)",
        "isinstance(result, str) or all(result[i].end <= result[i + 1].start for i in range(len(result) - 1))",
    ],
    examples=["book([Booking(0, 10)], 10, 20) == [Booking(0, 10), Booking(10, 20)]",
              "book([Booking(0, 10)], 5, 15) == 'err:overlap'"])
def book(cal: list[Booking], start: int, end: int) -> list[Booking] | str:
    if start >= end or start < 0:
        return "err:range"
    for b in cal:
        if start < b.end and b.start < end:
            return "err:overlap"
    return sorted([*cal, Booking(start, end)], key=lambda b: b.start)
