# glob_match

`glob_match(pattern: str, s: str) -> bool`

Return `True` if the whole string `s` matches the glob `pattern`.

Pattern syntax, read left to right:

- `*` matches any sequence of characters, including the empty one.
- `?` matches exactly one character.
- `[` starts a character class if the class is well formed: `[`, then an optional `!`, then one or more characters, then the next `]`. If there is no such `]`, or nothing between the `[` (and optional `!`) and that `]`, then this `[` is an ordinary character.
- Inside a class, a character followed by `-` and another character (as in `a-z`) is a range matching every character from the first to the second by code point; any other character (including a `-` at the start or end of the class) matches itself. A class matches exactly one character that is in the class, or, with `!`, one character that is not.
- Every other character matches itself.

Examples: `glob_match("a*b", "axxb") is True`, `glob_match("[!ab]", "a") is False`, `glob_match("[a-]", "-") is True`, `glob_match("[", "[") is True`, `glob_match("[]", "[]") is True`.
