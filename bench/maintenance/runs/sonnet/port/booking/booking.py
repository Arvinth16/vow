"""A calendar of half-open bookings sorted by start. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass

from vow.port import contract


@dataclass(frozen=True)
class Booking:
    start: int
    end: int


_DAY = 1440
_FULL_DAY = [Booking(i * 100, i * 100 + 10) for i in range(8)]


@contract(
    requires=["all(cal[i].end <= cal[i + 1].start for i in range(len(cal) - 1))",
              "all(b.start < b.end for b in cal)"],
    ensures=[
        "(0 <= start < end) or result == 'err:range'",
        "result != 'err:range' or not (0 <= start < end)",
        "not (0 <= start < end and end - start > 1440) or result == 'err:long'",
        "result != 'err:long' or (0 <= start < end and end - start > 1440)",
        "result != 'err:overlap' or (0 <= start < end and end - start <= 1440 "
        "and any(start < b.end + 10 and b.start < end + 10 for b in cal))",
        "result != 'err:full' or (0 <= start < end and end - start <= 1440 "
        "and all(start >= b.end + 10 or b.start >= end + 10 for b in cal) "
        "and sum(1 for b in cal if b.start // 1440 == start // 1440) >= 8)",
        "isinstance(result, str) or (end - start <= 1440 "
        "and sum(1 for b in cal if b.start // 1440 == start // 1440) < 8)",
        "isinstance(result, str) or len(result) == len(cal) + 1",
        "isinstance(result, str) or Booking(start, end) in result",
        "isinstance(result, str) or all(b in result for b in cal)",
        "isinstance(result, str) or all(result[i].start <= result[i + 1].start for i in range(len(result) - 1))",
        "isinstance(result, str) or all(start >= b.end + 10 or b.start >= end + 10 for b in cal)",
    ],
    examples=["book([Booking(0, 10)], 20, 30) == [Booking(0, 10), Booking(20, 30)]",
              "book([Booking(0, 10)], 19, 30) == 'err:overlap'",
              "book([Booking(20, 30)], 0, 10) == [Booking(0, 10), Booking(20, 30)]",
              "book([Booking(20, 30)], 0, 11) == 'err:overlap'",
              "book([], -1, 5) == 'err:range'",
              "book([Booking(0, 10)], 5, 15) == 'err:overlap'",
              "book([], 0, 1440) == [Booking(0, 1440)]",
              "book([], 0, 1441) == 'err:long'",
              "book([], -5, 2000) == 'err:range'",
              "book([Booking(0, 10)], 5, 2000) == 'err:long'",
              "book(_FULL_DAY, 900, 910) == 'err:full'",
              "book(_FULL_DAY, 0, 10) == 'err:overlap'",
              "book(_FULL_DAY, 1439, 1449) == 'err:full'",
              "book(_FULL_DAY, 1440, 1450) == [*_FULL_DAY, Booking(1440, 1450)]",
              "len(book(_FULL_DAY[:7], 900, 910)) == 8"])
def book(cal: list[Booking], start: int, end: int) -> list[Booking] | str:
    if start >= end or start < 0:
        return "err:range"
    if end - start > _DAY:
        return "err:long"
    for b in cal:
        if start < b.end + 10 and b.start < end + 10:
            return "err:overlap"
    if sum(1 for b in cal if b.start // _DAY == start // _DAY) >= 8:
        return "err:full"
    return sorted([*cal, Booking(start, end)], key=lambda b: b.start)


@contract(
    requires=["all(cal[i].end <= cal[i + 1].start for i in range(len(cal) - 1))",
              "all(b.start < b.end for b in cal)"],
    ensures=[
        "(result == 'err:missing') == (not any(b.start == start for b in cal))",
        "isinstance(result, str) or len(result) == len(cal) - 1",
        "isinstance(result, str) or all(b.start != start for b in result)",
        "isinstance(result, str) or all(b in cal for b in result)",
        "isinstance(result, str) or all(b in result for b in cal if b.start != start)",
        "isinstance(result, str) or all(result[i].start <= result[i + 1].start for i in range(len(result) - 1))",
    ],
    examples=["cancel([Booking(0, 10), Booking(20, 30)], 20) == [Booking(0, 10)]",
              "cancel([Booking(0, 10), Booking(20, 30)], 0) == [Booking(20, 30)]",
              "cancel([Booking(0, 10)], 5) == 'err:missing'",
              "cancel([], 0) == 'err:missing'"])
def cancel(cal: list[Booking], start: int) -> list[Booking] | str:
    if not any(b.start == start for b in cal):
        return "err:missing"
    return [b for b in cal if b.start != start]
