# ipv4_strict

`ipv4_strict(s: str) -> bool`

Return `True` exactly when `s` is a dotted-decimal IPv4 address in strict form:

- exactly four parts separated by `.`;
- each part is 1 to 3 ASCII digits (`0`-`9`) with value between 0 and 255;
- no leading zeros: a part may start with `0` only if it is exactly `"0"`;
- nothing else at all: no spaces, signs, letters, or empty parts.

Examples: `ipv4_strict("0.0.0.0") is True`, `ipv4_strict("255.255.255.255") is True`, `ipv4_strict("01.1.1.1") is False`, `ipv4_strict("256.1.1.1") is False`, `ipv4_strict("1.1.1") is False`.
