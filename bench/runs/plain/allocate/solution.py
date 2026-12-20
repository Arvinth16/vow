def allocate(total, weights):
    W = sum(weights)
    prods = [total * w for w in weights]
    res = [p // W for p in prods]
    left = total - sum(res)
    order = sorted(range(len(weights)), key=lambda i: (-(prods[i] % W), i))
    for i in order[:left]:
        res[i] += 1
    return res
