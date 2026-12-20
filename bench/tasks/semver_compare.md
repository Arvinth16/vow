# semver_compare

`semver_compare(a: str, b: str) -> int`

Compare two Semantic Versioning 2.0.0 version strings by precedence. Return `-1` if `a` has lower precedence, `0` if equal precedence, `1` if higher.

- Inputs are always valid: `MAJOR.MINOR.PATCH`, optionally followed by `-PRERELEASE`, optionally followed by `+BUILD`. MAJOR/MINOR/PATCH are non-negative integers without leading zeros. PRERELEASE and BUILD are dot-separated identifiers of ASCII letters, digits and hyphens.
- Compare MAJOR, MINOR, PATCH numerically, in that order.
- When those are equal, a version without a prerelease has higher precedence than one with a prerelease.
- Two prereleases are compared identifier by identifier from the left: identifiers made only of digits compare numerically; other identifiers compare lexically by ASCII value; a numeric identifier always has lower precedence than a non-numeric one. If all compared identifiers are equal, the version with more identifiers has higher precedence.
- BUILD metadata is ignored entirely.

Examples: `semver_compare("1.0.0-alpha", "1.0.0") == -1`, `semver_compare("1.0.0-2", "1.0.0-10") == -1`, `semver_compare("1.0.0-alpha.beta", "1.0.0-alpha.1") == 1`, `semver_compare("1.0.0+a", "1.0.0+b") == 0`.
