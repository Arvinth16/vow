# compare_versions

`compare_versions(a: str, b: str) -> int`

Compare two version strings. Return `-1` if `a < b`, `0` if equal, `1` if `a > b`.

- Inputs: each version is one or more groups of ASCII decimal digits separated by single dots, for example `"1.02.3"` (no empty groups, no other characters).
- Compare group by group from the left as integers (so `"01" == "1"` and `"10" > "9"`).
- A missing group counts as `0`, so `"1.0" == "1"` and `"0.0.1" > "0"`.

Examples: `compare_versions("1.10", "1.9") == 1`, `compare_versions("1.0", "1") == 0`.
