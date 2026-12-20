# parse_duration

`parse_duration(s: str) -> int | None`

Parse a duration like `"1h30m"` into a number of seconds. Return `None` if `s` is not valid.

A valid string is one or more components with no separators, in this order, each at most once: hours (`<digits>h`), then minutes (`<digits>m`), then seconds (`<digits>s`). Each `<digits>` is one or more ASCII digits `0`-`9` (leading zeros allowed, no sign, no decimal point). Any component may be omitted, but at least one must be present. Values have no upper limit (`"90m"` is valid). Nothing else is allowed: no spaces, no other characters.

The result is `hours * 3600 + minutes * 60 + seconds`.

Examples: `parse_duration("1h30m") == 5400`, `parse_duration("45s") == 45`, `parse_duration("30m1h") is None`, `parse_duration("") is None`, `parse_duration("1.5h") is None`.
