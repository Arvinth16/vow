# pricing

A cart is a list of `Line(unit_cents: int, qty: int)`. `total(lines, code)` returns the price in cents, or
an error. Pure function.

- Errors, checked in this order: `line` (any line has unit_cents < 0 or qty <= 0), `code` (code is not
  `""` or `"TEN"`).
- subtotal = sum of unit_cents * qty. Code `"TEN"` takes 10% off the subtotal, rounded down to the cent.
  total = subtotal - discount.

Python returns errors as the string `"err:<code>"`; Vow returns `Err("<code>")`.
