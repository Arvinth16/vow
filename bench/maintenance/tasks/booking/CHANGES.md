# Change requests (apply in order)

1. **Buffer.** Bookings now need 10 minutes of buffer between them. A new booking fails with `overlap` if
   the gap between it and any existing booking is less than 10 minutes, on either side (gap = the later
   booking's start minus the earlier booking's end). A gap of exactly 10 is fine.

2. **Cancel.** Add `cancel(cal, start)`: remove the booking that starts at `start` and return the new
   calendar, or the error `missing` if no booking starts there.

3. **Limits.** A booking may last at most 1440 minutes (error `long`). A day holds at most 8 bookings: the
   day of a booking is `start // 1440`, and a booking counts for the day it starts on. Booking a 9th on a
   day fails with `full`. Error order for `book` is now: `range`, `long`, `overlap`, `full`.
