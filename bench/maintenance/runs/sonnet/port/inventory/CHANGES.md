# Change requests (apply in order)

1. **Restock.** Add `restock(items, sku, n)`: add n units to the sku's qty. An unknown sku is added as a new
   item `Item(sku, n, 0)` at the end of the list. Error `amount` if n <= 0.

2. **Reserve many.** Add `reserve_many(items, reqs)` with `Req(sku: str, n: int)` (a dataclass in Python, a
   struct in Vow). All or nothing: apply the requests in order as `reserve` calls; if any fails, return that
   first error and reserve nothing. An empty request list returns the items unchanged.

3. **Low stock report.** Add `low_stock(items, threshold) -> list[str]`: the skus whose available units
   (qty - reserved) are below `threshold`, sorted alphabetically.
