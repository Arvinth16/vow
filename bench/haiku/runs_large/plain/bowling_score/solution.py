"""Ten-pin bowling score validation and scoring.

bowling_score(rolls) returns the score of a complete, valid game, or None.
"""

from __future__ import annotations


def _is_pin_count(value: object) -> bool:
    # bool is a subclass of int; reject it explicitly.
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 10


def bowling_score(rolls: list[int]) -> int | None:
    # Input validation at the boundary.
    if not isinstance(rolls, (list, tuple)):
        return None
    if not all(_is_pin_count(r) for r in rolls):
        return None

    n = len(rolls)
    i = 0

    # Structural validation of frames 1-9.
    for _ in range(9):
        if i >= n:
            return None  # incomplete game
        if rolls[i] == 10:
            i += 1  # strike ends the frame
        else:
            if i + 1 >= n:
                return None  # incomplete frame
            if rolls[i] + rolls[i + 1] > 10:
                return None  # invalid open/spare frame
            i += 2

    # Frame 10.
    if i >= n:
        return None
    first = rolls[i]
    if first == 10:
        # Strike: exactly two bonus rolls must follow.
        if i + 2 >= n:
            return None
        b1, b2 = rolls[i + 1], rolls[i + 2]
        if b1 != 10 and b1 + b2 > 10:
            return None
        i += 3
    else:
        if i + 1 >= n:
            return None
        second = rolls[i + 1]
        if first + second > 10:
            return None
        if first + second == 10:
            # Spare: exactly one bonus roll must follow.
            if i + 2 >= n:
                return None
            i += 3
        else:
            i += 2

    if i != n:
        return None  # rolls after the game is complete

    # Scoring. Structure is now known to be valid, so lookahead indices exist.
    score = 0
    i = 0
    for _ in range(9):
        if rolls[i] == 10:
            score += 10 + rolls[i + 1] + rolls[i + 2]
            i += 1
        elif rolls[i] + rolls[i + 1] == 10:
            score += 10 + rolls[i + 2]
            i += 2
        else:
            score += rolls[i] + rolls[i + 1]
            i += 2

    # Tenth frame scores all of its pins.
    score += sum(rolls[i:])
    return score
