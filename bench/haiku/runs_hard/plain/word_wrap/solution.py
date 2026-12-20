import re


def word_wrap(text: str, width: int) -> list[str]:
    """Greedily wrap text into lines of at most `width` characters.

    Words are maximal runs of letters. A word longer than `width` starts on a
    new line and is cut into full `width`-sized pieces; the final (possibly
    shorter) piece becomes the start of the next line, which later words may join.
    """
    lines: list[str] = []
    cur = ""  # current line under construction (empty means no line open)

    for word in re.findall(r"[A-Za-z]+", text):
        if len(word) <= width:
            if not cur:
                cur = word
            elif len(cur) + 1 + len(word) <= width:
                cur += " " + word
            else:
                lines.append(cur)
                cur = word
        else:
            # Long word: always begins on a fresh line.
            if cur:
                lines.append(cur)
                cur = ""
            pieces = [word[i:i + width] for i in range(0, len(word), width)]
            # Every piece except the last is a full line of its own.
            lines.extend(pieces[:-1])
            cur = pieces[-1]

    if cur:
        lines.append(cur)
    return lines
