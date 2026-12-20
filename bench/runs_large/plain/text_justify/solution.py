def text_justify(words, width):
    lines = []
    i, n = 0, len(words)
    while i < n:
        j = i
        total = 0
        while j < n and total + len(words[j]) + (j - i) <= width:
            total += len(words[j])
            j += 1
        group = words[i:j]
        if j >= n or len(group) == 1:
            line = " ".join(group)
            line += " " * (width - len(line))
        else:
            gaps = len(group) - 1
            spaces = width - total
            q, r = divmod(spaces, gaps)
            parts = []
            for k, w in enumerate(group[:-1]):
                parts.append(w)
                parts.append(" " * (q + (1 if k < r else 0)))
            parts.append(group[-1])
            line = "".join(parts)
        lines.append(line)
        i = j
    return lines
