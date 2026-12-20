def token_bucket(capacity, refill_per_sec, times, costs):
    cap = capacity * 1000
    tokens = cap
    out = []
    prev = None
    for t, c in zip(times, costs):
        if prev is not None:
            tokens = min(cap, tokens + (t - prev) * refill_per_sec)
        prev = t
        if tokens >= c * 1000:
            tokens -= c * 1000
            out.append(True)
        else:
            out.append(False)
    return out
