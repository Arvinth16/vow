"""eval_expr: evaluate an integer arithmetic expression.

Iterative (non-recursive) shunting-yard style evaluator, so deeply nested
parentheses or long chains of unary minus cannot hit the recursion limit.

Grammar:
    expr   := term (("+" | "-") term)*
    term   := factor (("*" | "/") factor)*
    factor := "-" factor | "(" expr ")" | number

Only ASCII digits form numbers and only the ASCII space character is
whitespace; any other character makes the input invalid. Division truncates
toward zero; division by zero makes the result None.
"""

from typing import List, Optional, Tuple

_DIGITS = "0123456789"
_PREC = {"+": 1, "-": 1, "*": 2, "/": 2}

# Largest chunk fed to int(): stays under CPython's int-string conversion
# limit (4300 digits by default) so no global interpreter setting is changed.
_CHUNK = 1000


class _Invalid(Exception):
    pass


def _parse_digits(text: str) -> int:
    """Convert a run of ASCII digits to an int of any size."""
    value = 0
    for start in range(0, len(text), _CHUNK):
        chunk = text[start:start + _CHUNK]
        value = value * (10 ** len(chunk)) + int(chunk)
    return value


def _trunc_div(a: int, b: int) -> int:
    """Integer division truncating toward zero. Raises on b == 0."""
    if b == 0:
        raise _Invalid("division by zero")
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def _apply(op: str, a: int, b: int) -> int:
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    return _trunc_div(a, b)


def _evaluate(s: str) -> int:
    values: List[int] = []
    # Entries are either ("op", symbol) or ("(", negations_before_group).
    ops: List[Tuple[str, object]] = []
    expect_operand = True   # True: a factor must come next; False: an operator or ')' must come next
    pending_neg = 0         # unary minus count waiting to be applied to the next factor

    def reduce_top() -> None:
        op = ops.pop()[1]
        b = values.pop()
        a = values.pop()
        values.append(_apply(op, a, b))  # type: ignore[arg-type]

    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == " ":
            i += 1
            continue

        if ch in _DIGITS:
            if not expect_operand:
                raise _Invalid("two operands in a row")
            j = i
            while j < n and s[j] in _DIGITS:
                j += 1
            value = _parse_digits(s[i:j])
            if pending_neg % 2 == 1:
                value = -value
            pending_neg = 0
            values.append(value)
            expect_operand = False
            i = j
            continue

        if ch == "-" and expect_operand:
            pending_neg += 1
            i += 1
            continue

        if ch in _PREC:
            if expect_operand:
                # Covers "+" in prefix position (no unary plus) and "*", "/" at start.
                raise _Invalid("operator without left operand")
            prec = _PREC[ch]
            # Left-associative: reduce every pending binary op of >= precedence.
            while ops and ops[-1][0] != "(" and _PREC[ops[-1][0]] >= prec:
                reduce_top()
            ops.append((ch, ch))
            expect_operand = True
            i += 1
            continue

        if ch == "(":
            if not expect_operand:
                raise _Invalid("'(' after an operand")
            ops.append(("(", pending_neg))
            pending_neg = 0
            i += 1
            continue

        if ch == ")":
            if expect_operand:
                raise _Invalid("')' where an operand is required")
            while ops and ops[-1][0] != "(":
                reduce_top()
            if not ops:
                raise _Invalid("unbalanced ')'")
            _, saved_neg = ops.pop()
            if saved_neg % 2 == 1:  # type: ignore[operator]
                values[-1] = -values[-1]
            expect_operand = False
            i += 1
            continue

        raise _Invalid("unexpected character")

    if expect_operand:
        raise _Invalid("input ends where an operand is required")
    while ops:
        if ops[-1][0] == "(":
            raise _Invalid("unclosed '('")
        reduce_top()
    if len(values) != 1:
        raise _Invalid("malformed expression")
    return values[0]


def eval_expr(s: str) -> Optional[int]:
    """Evaluate the integer expression ``s``.

    Returns the integer value, or ``None`` if ``s`` is not a valid expression
    or it divides by zero.
    """
    try:
        return _evaluate(s)
    except _Invalid:
        return None
