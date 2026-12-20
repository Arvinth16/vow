# token_bucket

`token_bucket(capacity: int, refill_per_sec: int, times: list[int], costs: list[int]) -> list[bool]`

Simulate a token-bucket rate limiter and return, for each request, whether it is allowed.

- Inputs: `capacity >= 1`, `refill_per_sec >= 0`; `times` (milliseconds, non-decreasing) and `costs` (each `>= 0`) have the same length, possibly 0.
- The bucket holds `capacity` tokens at the time of the first request.
- Before handling the request at time `t`, add `(t - previous_request_time) * refill_per_sec / 1000` tokens, counted exactly (fractions of a token are kept), and cap the total at `capacity`.
- A request with cost `c` is allowed if the bucket holds at least `c` tokens; then `c` tokens are removed. A refused request removes nothing.

Examples: `token_bucket(2, 1, [0, 0, 0, 1000], [1, 1, 1, 1]) == [True, True, False, True]`, `token_bucket(3, 2, [0, 500, 750], [3, 1, 1]) == [True, True, False]`.
