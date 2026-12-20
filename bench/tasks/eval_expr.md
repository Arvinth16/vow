# eval_expr

`eval_expr(s: str) -> int | None`

Evaluate an integer arithmetic expression. Return `None` if it is not valid or divides by zero.

- Tokens: non-negative integer literals (runs of ASCII digits), `+`, `-`, `*`, `/`, `(`, `)`. Spaces may appear between tokens and are ignored (they also separate tokens: `"1 2"` is two numbers in a row, which is invalid). Any other character makes the input invalid.
- Grammar (the whole input must match `expr`):
  - `expr := term (("+" | "-") term)*`
  - `term := factor (("*" | "/") factor)*`
  - `factor := "-" factor | "(" expr ")" | number`
- So `+` and `-` are left-associative at the lowest precedence, `*` and `/` are left-associative above them, and unary minus binds tightest (`-7/2` is `(-7)/2`). There is no unary plus.
- `/` is integer division that truncates toward zero (`-7/2 == -3`, `7/-2 == -3`). Division by zero anywhere makes the result `None`.
- Integers are unbounded. An empty or all-space input is invalid.

Examples: `eval_expr("1+2*3") == 7`, `eval_expr("(1+2)*3") == 9`, `eval_expr("-7/2") == -3`, `eval_expr("10/3*3") == 9`, `eval_expr("--3") == 3`, `eval_expr("2*(3") is None`, `eval_expr("1/0") is None`.
