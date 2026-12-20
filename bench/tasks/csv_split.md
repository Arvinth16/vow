# csv_split

`csv_split(line: str) -> list[str] | None`

Split one line of CSV into its fields, or return `None` if the line is malformed.

- Fields are separated by `,`. The line contains no newlines.
- A field is either unquoted or quoted.
- An unquoted field is any run of characters other than `,` and `"`. A `"` anywhere inside an unquoted field makes the line malformed.
- A quoted field starts with `"` and ends at the next `"` that is not part of a `""` pair. Inside it, `""` stands for one literal `"`, and commas are ordinary characters. The value is the text between the quotes with `""` replaced by `"`.
- After a quoted field's closing quote, the next character must be `,` or the end of the line; otherwise the line is malformed. A quoted field with no closing quote is malformed.
- An empty line is one empty field: `[""]`. A trailing comma means a final empty field.

Examples: `csv_split("a,b") == ["a", "b"]`, `csv_split('"a,b",c') == ["a,b", "c"]`, `csv_split('"a""b"') == ['a"b']`, `csv_split("a,") == ["a", ""]`, `csv_split('"a"b') is None`, `csv_split('a"b') is None`.
