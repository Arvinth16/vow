from typing import List


def text_justify(words: List[str], width: int) -> List[str]:
    """Fully justify words into lines of exactly `width` characters."""
    if not words:
        return []

    # Greedy packing: a line holds as many words as fit with single spaces.
    lines: List[List[str]] = []
    cur: List[str] = []
    cur_len = 0  # length of " ".join(cur)
    for w in words:
        if not cur:
            cur = [w]
            cur_len = len(w)
        elif cur_len + 1 + len(w) <= width:
            cur.append(w)
            cur_len += 1 + len(w)
        else:
            lines.append(cur)
            cur = [w]
            cur_len = len(w)
    lines.append(cur)

    out: List[str] = []
    last_index = len(lines) - 1
    for i, line in enumerate(lines):
        if i == last_index or len(line) == 1:
            # Left-justify: single spaces, then pad on the right.
            s = " ".join(line)
            out.append(s + " " * (width - len(s)))
            continue

        # Full justification: distribute spaces across gaps, left gaps get extra.
        gaps = len(line) - 1
        total_spaces = width - sum(len(w) for w in line)
        base, extra = divmod(total_spaces, gaps)
        parts = []
        for j, w in enumerate(line[:-1]):
            parts.append(w)
            parts.append(" " * (base + (1 if j < extra else 0)))
        parts.append(line[-1])
        out.append("".join(parts))
    return out
