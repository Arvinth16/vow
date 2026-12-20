# next_permutation

`next_permutation(xs: list[int]) -> list[int]`

Return the next permutation of `xs` in lexicographic order, as a new list. If `xs` is already the last permutation (non-increasing), return its elements sorted in ascending order.

- Inputs: `xs` may be empty and may contain duplicate values.

Examples: `next_permutation([1, 2, 3]) == [1, 3, 2]`, `next_permutation([3, 2, 1]) == [1, 2, 3]`, `next_permutation([1, 1, 5]) == [1, 5, 1]`.
