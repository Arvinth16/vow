# bowling_score

`bowling_score(rolls: list[int]) -> int | None`

Return the score of a complete ten-pin bowling game given the pins knocked down by each roll, or `None` if the rolls are not exactly one complete, valid game.

- Every roll must be between 0 and 10.
- Frames 1 to 9: a roll of 10 is a strike and ends the frame. Otherwise the frame has two rolls whose sum is at most 10; a sum of exactly 10 is a spare.
- Frame score: an open frame scores its pins; a spare scores 10 plus the next roll; a strike scores 10 plus the next two rolls. Those bonus rolls must exist, or the game is incomplete.
- Frame 10: after a strike, exactly two bonus rolls follow; if the first bonus roll is not a strike, the two bonus rolls sum to at most 10. After a spare, exactly one bonus roll follows (0 to 10). Otherwise, the frame is just its two rolls. The 10th frame scores all of its pins.
- Too few rolls (game incomplete) or any roll after the game is complete makes the result `None`.

Examples: `bowling_score([10] * 12) == 300`, `bowling_score([5, 5] * 10 + [5]) == 150`, `bowling_score([0] * 18 + [10, 3, 7]) == 20`, `bowling_score([10] * 11) is None`.
