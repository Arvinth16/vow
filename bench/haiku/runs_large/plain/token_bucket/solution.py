from fractions import Fraction


def token_bucket(capacity: int, refill_per_sec: int, times: list[int], costs: list[int]) -> list[bool]:
    """Simulate a token-bucket rate limiter; return whether each request is allowed.

    Exact arithmetic is used via Fraction so fractional tokens are kept precisely.
    """
    if len(times) != len(costs):
        raise ValueError("times and costs must have the same length")

    cap = Fraction(capacity)
    tokens = cap  # bucket starts full at the first request
    result: list[bool] = []
    if not times:
        return result

    prev = times[0]
    for i, (t, c) in enumerate(zip(times, costs)):
        if i > 0:
            tokens = min(cap, tokens + Fraction((t - prev) * refill_per_sec, 1000))
        prev = t
        if tokens >= c:
            tokens -= c
            result.append(True)
        else:
            result.append(False)
    return result
