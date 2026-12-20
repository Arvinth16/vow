# allocate

`allocate(total: int, weights: list[int]) -> list[int]`

Split `total` cents into `len(weights)` parts in proportion to `weights`.

- Inputs: `total >= 0`; `weights` is non-empty and every weight is `>= 1`.
- Let `W = sum(weights)`. Part `i` starts at `floor(total * weights[i] / W)`.
- The cents left over (`total` minus the sum of those floors) are handed out one cent each to the parts with the largest remainder `(total * weights[i]) mod W`. Ties are broken by lower index first.
- The result always sums to exactly `total`.

Examples: `allocate(100, [1, 1, 1]) == [34, 33, 33]`, `allocate(7, [1, 2, 3]) == [1, 2, 4]`.
