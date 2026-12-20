def uk_income_tax(income: int) -> int:
    allowance = 12570
    if income > 100000:
        allowance = max(0, allowance - (income - 100000) // 2)
    t = max(0, income - allowance)
    a = min(t, 37700)
    b = max(0, min(t, 125140) - 37700)
    c = max(0, t - 125140)
    return (20 * a + 40 * b + 45 * c) // 100
