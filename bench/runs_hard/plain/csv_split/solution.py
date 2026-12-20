def csv_split(line):
    n = len(line)
    fields = []
    i = 0
    while True:
        if i < n and line[i] == '"':
            i += 1
            buf = []
            while True:
                if i >= n:
                    return None
                c = line[i]
                if c == '"':
                    if i + 1 < n and line[i + 1] == '"':
                        buf.append('"')
                        i += 2
                        continue
                    i += 1
                    break
                buf.append(c)
                i += 1
            fields.append(''.join(buf))
            if i >= n:
                return fields
            if line[i] != ',':
                return None
            i += 1
        else:
            j = i
            while j < n and line[j] != ',':
                if line[j] == '"':
                    return None
                j += 1
            fields.append(line[i:j])
            if j >= n:
                return fields
            i = j + 1
