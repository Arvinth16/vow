import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from solution import token_bucket


def test_examples():
    assert token_bucket(2, 1, [0, 0, 0, 1000], [1, 1, 1, 1]) == [True, True, False, True]
    assert token_bucket(3, 2, [0, 500, 750], [3, 1, 1]) == [True, True, False]


def test_empty():
    assert token_bucket(1, 1, [], []) == []


def test_zero_cost_and_zero_refill():
    assert token_bucket(1, 0, [0, 10, 10**9], [0, 1, 1]) == [True, True, False]


def test_cap_applies():
    # long idle period must not exceed capacity
    assert token_bucket(2, 1000, [0, 10**6, 10**6], [2, 2, 1]) == [True, True, False]


def test_fractional_accumulation():
    # 1 token per 3 s at refill 1/s... use refill 1 over 1000ms steps: 0.5 tokens per 500ms
    assert token_bucket(1, 1, [0, 0, 500, 1000], [1, 1, 1, 1]) == [True, False, False, True]


def test_refused_request_keeps_time_advancing():
    # refused request at t=500 still updates previous time; 500ms later adds 0.5 only
    assert token_bucket(1, 1, [0, 500, 1000], [1, 1, 1]) == [True, False, True]
