def shipping_cost(weight_grams: int, express: bool) -> int:
    w = weight_grams
    if w <= 500:
        p = 499
    elif w <= 2000:
        p = 499 + 150 * (-(-(w - 500) // 250))
    else:
        p = 1399 + 100 * (-(-(w - 2000) // 1000))
    if express:
        p = p * 2 + 300
    return min(p, 9999)
