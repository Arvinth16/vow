from __future__ import annotations


def csv_split(line: str) -> list[str] | None:
    """Split one line of CSV into fields, or return None if malformed."""
    fields: list[str] = []
    n = len(line)
    i = 0
    while True:
        if i < n and line[i] == '"':
            # Quoted field.
            i += 1
            buf: list[str] = []
            while True:
                if i >= n:
                    return None  # no closing quote
                c = line[i]
                if c == '"':
                    if i + 1 < n and line[i + 1] == '"':
                        buf.append('"')
                        i += 2
                    else:
                        i += 1  # closing quote
                        break
                else:
                    buf.append(c)
                    i += 1
            fields.append("".join(buf))
            if i == n:
                return fields
            if line[i] != ",":
                return None  # junk after closing quote
            i += 1
        else:
            # Unquoted field: run of chars other than ',' and '"'.
            j = i
            while j < n and line[j] not in ',"':
                j += 1
            if j < n and line[j] == '"':
                return None  # quote inside unquoted field
            fields.append(line[i:j])
            if j == n:
                return fields
            i = j + 1  # skip the comma
