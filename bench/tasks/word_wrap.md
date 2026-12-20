# word_wrap

`word_wrap(text: str, width: int) -> list[str]`

Greedily wrap `text` into lines of at most `width` characters.

- Inputs: `text` contains only lowercase letters and spaces; `width >= 1`.
- Words are maximal runs of letters; spaces only separate words (leading, trailing and repeated spaces carry no meaning).
- Fill each line with as many words as fit, joined by single spaces, without exceeding `width`. When the next word does not fit, start a new line with it.
- A word longer than `width` always starts on a new line and is cut into pieces of exactly `width` characters; each full piece is its own line, and the final, possibly shorter, piece starts the next line, which later words may join.
- Return the lines in order; no words means `[]`.

Examples: `word_wrap("hello world", 5) == ["hello", "world"]`, `word_wrap("a b c", 3) == ["a b", "c"]`, `word_wrap("ab abcdefg c", 3) == ["ab", "abc", "def", "g c"]`.
