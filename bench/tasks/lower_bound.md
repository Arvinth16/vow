# lower_bound

`lower_bound(xs: list[int], target: int) -> int`

Return the smallest index `i` such that `xs[i] >= target`, or `len(xs)` if no element is `>= target`.

- Inputs: `xs` is sorted in non-decreasing order and may contain duplicates; it may be empty.

Examples: `lower_bound([1, 2, 2, 3], 2) == 1`, `lower_bound([1, 2, 3], 4) == 3`, `lower_bound([], 5) == 0`.
