# spiral_order

`spiral_order(rows: int, cols: int) -> list[int]`

A grid has `rows` rows and `cols` columns; the cell in row `r`, column `c` has index `r * cols + c`. Return the indices of all cells in the order a clockwise spiral visits them: start at the top-left cell, go right along the top row, then down the right column, then left along the bottom row, then up the left column, then continue inward. Each cell appears exactly once.

- Inputs: `rows >= 0`, `cols >= 0`. If either is 0, return `[]`.

Examples: `spiral_order(2, 2) == [0, 1, 3, 2]`, `spiral_order(3, 3) == [0, 1, 2, 5, 8, 7, 6, 3, 4]`, `spiral_order(1, 3) == [0, 1, 2]`.
