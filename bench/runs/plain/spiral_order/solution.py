def spiral_order(rows: int, cols: int) -> list[int]:
    if rows <= 0 or cols <= 0:
        return []
    out = []
    top, bottom, left, right = 0, rows - 1, 0, cols - 1
    while top <= bottom and left <= right:
        for c in range(left, right + 1):
            out.append(top * cols + c)
        for r in range(top + 1, bottom + 1):
            out.append(r * cols + right)
        if top < bottom:
            for c in range(right - 1, left - 1, -1):
                out.append(bottom * cols + c)
        if left < right:
            for r in range(bottom - 1, top, -1):
                out.append(r * cols + left)
        top += 1; bottom -= 1; left += 1; right -= 1
    return out
