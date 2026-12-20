# booking

A calendar is a list of `Booking(start: int, end: int)` (minutes since an epoch, half-open: a booking covers
`start <= t < end`), sorted by `start`. All functions are pure.

`book(cal, start, end)` adds a booking and returns the new calendar, still sorted by start, or an error.

- Errors, checked in this order: `range` (start >= end, or start < 0), `overlap` (the new booking overlaps
  an existing one; touching ends such as [0, 10) and [10, 20) do not overlap).

Python returns errors as the string `"err:<code>"`; Vow returns `Err("<code>")`.
