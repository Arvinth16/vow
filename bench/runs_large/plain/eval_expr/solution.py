import sys

try:
    sys.set_int_max_str_digits(0)
except AttributeError:
    pass

_PREC = {'+': 1, '-': 1, '*': 2, '/': 2}


def _apply(op, vals):
    if op == 'neg':
        vals.append(-vals.pop())
        return True
    b = vals.pop()
    a = vals.pop()
    if op == '+':
        vals.append(a + b)
    elif op == '-':
        vals.append(a - b)
    elif op == '*':
        vals.append(a * b)
    else:
        if b == 0:
            return False
        q = abs(a) // abs(b)
        vals.append(q if (a < 0) == (b < 0) else -q)
    return True


def eval_expr(s):
    if not isinstance(s, str):
        return None
    vals = []
    ops = []
    expect_operand = True
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c == ' ':
            i += 1
            continue
        if c in '0123456789':
            if not expect_operand:
                return None
            j = i
            while j < n and s[j] in '0123456789':
                j += 1
            vals.append(int(s[i:j]))
            i = j
            expect_operand = False
            continue
        if expect_operand:
            if c == '-':
                ops.append('neg')
            elif c == '(':
                ops.append('(')
            else:
                return None
        else:
            if c in _PREC:
                p = _PREC[c]
                while ops and ops[-1] != '(' and (ops[-1] == 'neg' or _PREC[ops[-1]] >= p):
                    if not _apply(ops.pop(), vals):
                        return None
                ops.append(c)
                expect_operand = True
            elif c == ')':
                while ops and ops[-1] != '(':
                    if not _apply(ops.pop(), vals):
                        return None
                if not ops:
                    return None
                ops.pop()
            else:
                return None
        i += 1
    if expect_operand:
        return None
    while ops:
        op = ops.pop()
        if op == '(':
            return None
        if not _apply(op, vals):
            return None
    return vals[0] if len(vals) == 1 else None
