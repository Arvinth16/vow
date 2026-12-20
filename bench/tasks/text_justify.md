# text_justify

`text_justify(words: list[str], width: int) -> list[str]`

Fully justify a list of words into lines of exactly `width` characters.

- Inputs: every word is non-empty, has no spaces, and is at most `width` long; `words` may be empty (return `[]`).
- Pack words greedily: each line takes as many words as fit with at least one space between consecutive words.
- Every line except the last, if it has two or more words, is padded to exactly `width` by distributing spaces between words as evenly as possible; when the spaces don't divide evenly, the gaps on the left get one more space than the gaps on the right.
- The last line, and any line with a single word, is left-justified: words separated by single spaces, then spaces appended on the right to reach `width`.

Example: `text_justify(["this", "is", "an", "example", "of", "text", "justification."], 16) == ["this    is    an", "example  of text", "justification.  "]`.
