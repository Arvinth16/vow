# roman_to_int

`roman_to_int(s: str) -> int | None`

Return the value of `s` if it is a Roman numeral written in standard form for a number from 1 to 3999, otherwise `None`.

- Standard form is the unique canonical spelling: thousands `M`, `MM`, `MMM`; then hundreds from `C`, `CC`, `CCC`, `CD`, `D`, `DC`, `DCC`, `DCCC`, `CM`; then tens from `X`, `XX`, `XXX`, `XL`, `L`, `LX`, `LXX`, `LXXX`, `XC`; then units from `I`, `II`, `III`, `IV`, `V`, `VI`, `VII`, `VIII`, `IX`. Each group may be absent (that digit is 0), but the string must be non-empty.
- Uppercase only. Anything else (for example `"IIII"`, `"IC"`, `"VX"`, `"MMMM"`, `""`) is `None`.

Examples: `roman_to_int("MCMXCIV") == 1994`, `roman_to_int("XLIX") == 49`, `roman_to_int("IIII") is None`, `roman_to_int("IC") is None`.
