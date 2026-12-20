# inventory

Stock is a list of `Item(sku: str, qty: int, reserved: int)` with unique skus and 0 <= reserved <= qty.
All functions are pure and return the new list (items keep their order) or an error.

- `reserve(items, sku, n)`: reserve n more units. `release(items, sku, n)`: give back n reserved units.
  `ship(items, sku, n)`: ship n reserved units (qty and reserved both drop by n).
- Errors, checked in this order: `amount` (n <= 0), `sku` (no item with that sku), then `stock` for reserve
  (fewer than n unreserved units, i.e. qty - reserved < n) or `reserved` for release and ship (n > reserved).

Python returns errors as the string `"err:<code>"`; Vow returns `Err("<code>")`.
