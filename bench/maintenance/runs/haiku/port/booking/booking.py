"""A calendar of half-open bookings sorted by start, with a 10-minute buffer,
at most 1440 minutes per booking and at most 8 bookings per day. See SPEC.md."""
from __future__ import annotations

from dataclasses import dataclass

from vow.port import contract


@dataclass(frozen=True)
class Booking:
    start: int
    end: int


@contract(
    requires=["all(cal[i + 1].start - cal[i].end >= 10 for i in range(len(cal) - 1))",
              "all(b.start < b.end for b in cal)",
              "all(b.end - b.start <= 1440 for b in cal)",
              "all(sum(1 for c in cal if c.start // 1440 == b.start // 1440) <= 8 for b in cal)"],
    ensures=[
        "((0 <= start < end) == (result != 'err:range'))",
        "(result == 'err:long') == ((0 <= start < end) and end - start > 1440)",
        "(result == 'err:overlap') == ((0 <= start < end) and end - start <= 1440 and "
        "any(start < b.end + 10 and b.start < end + 10 for b in cal))",
        "(result == 'err:full') == ((0 <= start < end) and end - start <= 1440 and "
        "not any(start < b.end + 10 and b.start < end + 10 for b in cal) and "
        "sum(1 for b in cal if b.start // 1440 == start // 1440) >= 8)",
        "isinstance(result, str) or len(result) == len(cal) + 1",
        "isinstance(result, str) or Booking(start, end) in result",
        "isinstance(result, str) or all(b in result for b in cal)",
        "isinstance(result, str) or all(result[i + 1].start - result[i].end >= 10 for i in range(len(result) - 1))",
        "isinstance(result, str) or all(b.end - b.start <= 1440 for b in result)",
        "isinstance(result, str) or all(sum(1 for c in result if c.start // 1440 == b.start // 1440) <= 8 for b in result)",
    ],
    examples=["book([Booking(0, 10)], 20, 30) == [Booking(0, 10), Booking(20, 30)]",
              "book([Booking(0, 10)], 10, 20) == 'err:overlap'",
              "book([Booking(0, 10)], 5, 15) == 'err:overlap'",
              "book([Booking(0, 10)], 19, 30) == 'err:overlap'",
              "book([Booking(30, 40)], 0, 20) == [Booking(0, 20), Booking(30, 40)]",
              "book([Booking(30, 40)], 0, 21) == 'err:overlap'",
              "book([], -1, 5) == 'err:range'",
              "book([Booking(0, 10)], 5, 5) == 'err:range'",
              "book([], 0, 1440) == [Booking(0, 1440)]",
              "book([], 0, 1441) == 'err:long'",
              "book([Booking(0, 10)], 0, 1500) == 'err:long'",
              "book([Booking(0, 10), Booking(20, 30), Booking(40, 50), Booking(60, 70), Booking(80, 90), "
              "Booking(100, 110), Booking(120, 130), Booking(140, 150)], 160, 170) == 'err:full'",
              "book([Booking(0, 10), Booking(20, 30), Booking(40, 50), Booking(60, 70), Booking(80, 90), "
              "Booking(100, 110), Booking(120, 130), Booking(140, 150)], 5, 15) == 'err:overlap'",
              "len(book([Booking(0, 10), Booking(20, 30), Booking(40, 50), Booking(60, 70), Booking(80, 90), "
              "Booking(100, 110), Booking(120, 130), Booking(140, 150)], 1600, 1610)) == 9",
              "book([Booking(0, 10), Booking(20, 30), Booking(40, 50), Booking(60, 70), Booking(80, 90), Booking(100, 110), Booking(120, 130), Booking(140, 150)], 1430, 1440) == 'err:full'",
              "book([Booking(0, 10), Booking(20, 30), Booking(40, 50), Booking(60, 70), Booking(80, 90), Booking(100, 110), Booking(120, 130), Booking(140, 150)], 1439, 1440) == 'err:full'",
              "len(book([Booking(0, 10), Booking(20, 30), Booking(40, 50), Booking(60, 70), Booking(80, 90), Booking(100, 110), Booking(120, 130)], 160, 170)) == 8",
              "book([Booking(1440, 1450), Booking(1470, 1480), Booking(1490, 1500), Booking(1510, 1520), "
              "Booking(1530, 1540), Booking(1550, 1560), Booking(1570, 1580), Booking(1590, 1600)], 1610, 1620) == 'err:full'",
              "book([Booking(1460, 1470), Booking(1480, 1490), Booking(1500, 1510), Booking(1520, 1530), "
              "Booking(1540, 1550), Booking(1560, 1570), Booking(1580, 1590), Booking(1600, 1610)], 1440, 1450) == 'err:full'",
              "len(book([Booking(1439, 1449), Booking(1460, 1470), Booking(1480, 1490), Booking(1500, 1510), "
              "Booking(1520, 1530), Booking(1540, 1550), Booking(1560, 1570), Booking(1580, 1590)], 1600, 1610)) == 9"])
def book(cal: list[Booking], start: int, end: int) -> list[Booking] | str:
    if start >= end or start < 0:
        return "err:range"
    if end - start > 1440:
        return "err:long"
    for b in cal:
        if start < b.end + 10 and b.start < end + 10:
            return "err:overlap"
    day = start // 1440
    if sum(1 for b in cal if b.start // 1440 == day) >= 8:
        return "err:full"
    return sorted([*cal, Booking(start, end)], key=lambda b: b.start)


@contract(
    requires=["all(cal[i + 1].start - cal[i].end >= 10 for i in range(len(cal) - 1))",
              "all(b.start < b.end for b in cal)",
              "all(b.end - b.start <= 1440 for b in cal)",
              "all(sum(1 for c in cal if c.start // 1440 == b.start // 1440) <= 8 for b in cal)"],
    ensures=[
        "(result == 'err:missing') == (not any(b.start == start for b in cal))",
        "isinstance(result, str) or len(result) == len(cal) - 1",
        "isinstance(result, str) or all(b in cal for b in result)",
        "isinstance(result, str) or all(b in result for b in cal if b.start != start)",
        "isinstance(result, str) or not any(b.start == start for b in result)",
        "isinstance(result, str) or all(result[i + 1].start - result[i].end >= 10 for i in range(len(result) - 1))",
    ],
    examples=["cancel([Booking(0, 10), Booking(20, 30)], 0) == [Booking(20, 30)]",
              "cancel([Booking(0, 10), Booking(20, 30)], 20) == [Booking(0, 10)]",
              "cancel([Booking(0, 10)], 5) == 'err:missing'",
              "cancel([], 0) == 'err:missing'"])
def cancel(cal: list[Booking], start: int) -> list[Booking] | str:
    if not any(b.start == start for b in cal):
        return "err:missing"
    return [b for b in cal if b.start != start]
