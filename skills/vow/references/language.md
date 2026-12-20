# Vow language reference

Vow is a small, Rust-like language for AI agents. Every function states what it needs (`requires`) and what it promises (`ensures`). The toolchain then proves those promises with an SMT solver, turns them into property tests, plants bugs to check the promises are strong enough, and compiles to plain Python. There is one way to write each thing; the compiler rejects the others with a fix.

## The loop

1. Write each function's contract first, from the task's intent, before its body: `requires`, `ensures`, `example`.
2. Write the body.
3. Run `vow verify FILE.vow`. Read every line. Fix the code, not the contract, unless the contract misstates the intent.
4. Repeat until `VERDICT: PASS`, or `WARN` with every remaining item explained.
5. `vow build FILE.vow` writes `FILE.py`. `vow run FILE.vow` runs `main`.

## A complete program

```vow
type Cents = Int where self >= 0

struct Account {
  id: Str,
  balance: Cents,
}

enum WithdrawError {
  NonPositive,
  Insufficient(short_by: Int),
}

/// Take money out; never overdraws.
fn withdraw(acct: Account, amount: Int) -> Result[Account, WithdrawError]
  ensures match result {
    Ok(a) => amount > 0 && a.balance == acct.balance - amount,
    Err(WithdrawError.NonPositive) => amount <= 0,
    Err(WithdrawError.Insufficient(s)) => s == amount - acct.balance && s > 0,
  }
  example withdraw(Account { id: "a", balance: 10 }, 3) == Ok(Account { id: "a", balance: 7 })
{
  if amount <= 0 {
    return Err(WithdrawError.NonPositive)
  }
  if acct.balance < amount {
    return Err(WithdrawError.Insufficient(amount - acct.balance))
  }
  Ok(Account { id: acct.id, balance: acct.balance - amount })
}

fn main() -> Unit
  effects [io]
{
  match withdraw(Account { id: "alice", balance: 100 }, 30) {
    Ok(a) => print("left: " ++ to_str(a.balance)),
    Err(_) => print("failed"),
  }
}
```

## Syntax rules

- No semicolons. One statement per line. A line that starts with `&&`, `||` or `==>` continues the previous expression; any other operator must end the line to continue it.
- Comments: `// line`, `/// doc` (attached to the next item). No block comments.
- Every function states its return type: `fn f(x: Int) -> Int`. Use `-> Unit` for none.
- Blocks are expressions: the last line of a block is its value. `if` and `match` are expressions.
- Names are never shadowed: a name means one thing in a function.
- Spellings from other languages are errors with a fix: `and`/`or`/`not` (use `&&`, `||`, `!`), `null`/`nil` (use `None`), `elif` (use `else if`), `x.f()` methods (use `f(x)`), `xs[a:b]` (use `slice(xs, a, b)`), tuples (use a struct), `T<U>` generics (use `T[U]`), `import` (use `use`), `lambda` (use `fn(x: T) -> U { ... }`).

## Types

| Type | Values | Python |
|---|---|---|
| `Int` | unbounded integers | `int` |
| `Nat` | `Int where self >= 0` | `int` |
| `Bool` | `true`, `false` | `bool` |
| `Float` | `1.5`, `2.0` (not proved, only tested) | `float` |
| `Str` | `"text"`, escapes `\n \t \" \\` | `str` |
| `Unit` | `()` | `None` |
| `List[T]` | `[1, 2, 3]`, immutable | `tuple` |
| `Map[K, V]` | `empty_map()`, immutable | `dict` |
| `Option[T]` | `Some(x)`, `None` | `Some(x)`, `NONE` |
| `Result[T, E]` | `Ok(x)`, `Err(e)` | `Ok(x)`, `Err(e)` |
| `fn(A, B) -> R` | a pure function value | a Python callable |

There are no implicit conversions: `to_float(i)`, `to_str(x)`, `floor(f)`. All values are immutable; "changing" a list or struct builds a new one (`push`, `set`, `insert`, or a new struct literal).

**Refinement types** name a checked subset: `type Percent = Int where 0 <= self && self <= 100`. A plain `Int` flows into a `Percent` anywhere (argument, return, field, `let x: Percent = ...`), and each such place becomes a proof obligation. `Percent(x)` makes the check explicit. Arithmetic on a refinement gives its base type.

**Structs**: `struct Point { x: Int, y: Int }` with optional `invariant self.x <= self.y` lines after the closing brace. Build with `Point { x: 1, y: 2 }` (every field, no defaults); read with `p.x`. Construction checks field refinements and invariants, also when Python code builds one.

**Enums**: `enum Shape { Circle(r: Int), Square(side: Int), Empty }`. Build with `Shape.Circle(3)` and `Shape.Empty`. Variants are always qualified, in patterns too.

**Generic functions** take type parameters in square brackets: `fn first[T](xs: List[T]) -> Option[T]`. Inside the body `T` is opaque: values of type `T` can be stored, passed on and compared with `==`, nothing else, so a generic function is proved once for every element type. Callers don't write the type; it is inferred at each call. Structs and enums are not generic.

**Function values.** `fn(x: Int) -> Int { x * k }` is a closure; a named pure function can be passed too (`map(xs, double)`). A function value is pure: it can't perform effects, can't `return`, `break` or use `?` outside its own body, and can only capture `let` bindings, so it gives the same answer whenever it is called. Function values can't be compared. Inside the prover a call through a function value is an uninterpreted function of its arguments (equal arguments give equal results, nothing else is assumed), and the body of a closure is checked at run time and by tests, not proved. Property tests generate function arguments (constants, identity, `x + k`, `x * k`, `x > k`, `x % m == 0`).

## Functions and contracts

```vow
fn name(a: T, b: U) -> R
  requires <Bool>          // caller must guarantee; repeatable
  ensures <Bool>           // function guarantees; `result` is the return value; repeatable
  example <Bool>           // a concrete case, e.g. f(2, 3) == 5; repeatable
  decreases <Int>          // for recursive functions: shrinks on each call, stays >= 0
  effects [io, fs]         // side effects; omit for a pure function
  partial                  // may not terminate (opts out of `decreases`)
{
  body
}
```

- Contracts are pure Vow expressions, including calls to your own pure functions and the builtins below. They run at run time, are proved statically when possible, and drive property tests.
- An `ensures` that does not mention `result`, or holds for every result, is flagged: it promises nothing.
- Implication: `a ==> b`. Quantifiers: `forall i in range(0, len(xs)): xs[i] >= 0`, `exists x in xs: x == 0`. Wrap a quantifier in parentheses when more follows it.
- Recursion needs `decreases`. Functions that call each other (a recursive-descent parser, `is_even`/`is_odd`) each need a `decreases`, and every call inside the cycle must make the callee's measure smaller than the caller's (for example the remaining input length). Without measures, mark them `partial`.
- `extern fn sqrt2(x: Float) -> Float requires x >= 0.0 ensures result >= 0.0 = "math.sqrt"` calls Python. Its contract is trusted, not proved; it is still checked at run time.
- Each `requires` clause must itself be well defined (an index or divisor in it is a proof obligation), assuming the clauses before it.

## Modules

`use geo::shapes` at the top of a file brings in every item of `geo/shapes.vow`, looked up next to the file and then in each folder above it up to the project root (the folder with `.git`). Imported functions are trusted by their contracts: `vow verify main.vow` proves, tests and audits only main.vow's own functions, and calls into a module are checked against the module's `requires` and use its `ensures`. Verify each module file on its own. Two items with the same name are an error; a module that `use`s itself through others is a cycle error.

## Statements

```vow
let x = 5                     // immutable
let xs: List[Int] = []        // empty lists and maps need a type
var total = 0                 // mutable; an unannotated var holds the base type (Nat -> Int)
total += x                    // also -=, *=, and plain =
assert total >= 0             // a proof obligation, checked at run time
return value                  // early return
while lo < hi                 // every while loop needs `decreases` (unless the fn is `partial`)
  invariant 0 <= lo && lo <= hi
  decreases hi - lo
{ ... }
for x in xs { ... }           // over a List (or the characters of a Str); always terminates
for i in range(0, n) invariant total >= 0 { ... }
```

`break` leaves the innermost loop. `continue` skips to the next iteration. In a `while`, the loop invariants and the `decreases` measure are still checked at a `continue`, so a `continue` that skips progress is caught.

## Expressions

Operators by precedence, low to high: `==>`, `||`, `&&`, comparisons (`== != < <= > >=`, which do not chain), `+ - ++`, `* / %`, unary `- !`, then calls, indexing `xs[i]`, fields `p.x`, and `?`.

- `/` and `%` on Int are Euclidean: the remainder is never negative. The divisor is a proof obligation (`!= 0`).
- `xs[i]` is a proof obligation (`0 <= i && i < len(xs)`). Use `get(xs, i)` for an `Option`.
- `++` joins two Str or two List values.
- `==` compares any two values of the same type structurally. `<`, `<=`, `>`, `>=` order Int, Float and Str (Str by code point).
- `e?` unwraps `Ok`/`Some`, or returns the `Err`/`None` from the current function (which must return the same kind).
- `match` must be exhaustive. Patterns: `_`, a name, literals (`0`, `"a"`, `true`), `Some(p)`, `None`, `Ok(p)`, `Err(p)`, `Enum.Variant(p, ...)`, `Enum.Unit`.
- `hole` stands for code you have not written yet. `vow check` reports its expected type and the variables in scope.
- `unreachable()` claims a point can never run; that claim is a proof obligation.

## Builtins

Pure: `map(xs, f)`, `filter(xs, f)`, `fold(xs, init, f)`, `find(xs, f)` (an Option), `len`, `range(lo, hi)`, `push(xs, v)`, `slice(xs, lo, hi)` (requires `0 <= lo <= hi <= len`), `get(xs, i)`, `set(xs, i, v)` (requires bounds), `contains`, `count`, `index_of`, `sum`, `product`, `is_sorted`, `sorted`, `reverse`, `is_permutation`, `all_distinct`, `min`, `max`, `min_of`, `max_of`, `abs`, `pow(b, e)` (requires `e >= 0`), `to_str`, `to_float`, `floor`, `round`, `sqrt` (requires `x >= 0.0`), `parse_int`, `parse_float`, `chars`, `split(s, sep)` (requires `sep != ""`), `join`, `trim`, `lower`, `upper`, `starts_with`, `ends_with`, `replace`, `unwrap_or`, `is_some`, `is_none`, `is_ok`, `is_err`, `empty_map`, `insert`, `remove`, `has_key`, `keys`, `values`.

Effects: `print`, `eprint`, `read_line` (io); `read_file`, `write_file` (fs); `random_int` (rand); `now_ms` (time); `env_var`, `args` (env). A function that calls one must list the effect, and so must its callers. Contracts and examples can't use effects.

## Tests

`test "name" { assert ... }` blocks may use any effect and run with `vow test`.

## The toolchain

| Command | Does |
|---|---|
| `vow check F` | types, effects, totality, exhaustiveness; lists proof obligations |
| `vow prove F` | proves obligations with z3; counterexamples are re-run to confirm them |
| `vow test F` | examples, then property tests from every contract (minimal failing input) |
| `vow audit F` | plants bugs in each body; a survivor means the contract allows a wrong program |
| `vow verify F` | all of the above with a receipt; `--json`; `--strict` makes warnings fail |
| `vow lock F` | freezes contracts; later `verify` fails if any got weaker, and `vow lock` refuses to re-lock a weaker one (a human passes `--accept-weakening`) |
| `vow build F` | writes Python (`--standalone` inlines the runtime). Python callers may pass lists; they arrive as tuples. |
| `vow run F` | runs `main` |
| `vow explain CODE` | explains a diagnostic code (`all` lists them) |
| `vow port F.py` | Python files: property-tests and mutation-audits every `@contract` function (see below); `--lock` freezes the contracts |

Proof results are deterministic: z3 gets a fixed budget of solver steps, not seconds, so a verdict is the same on any machine and under any load.

## Contracts on existing Python (`vow port`)

```python
from vow.port import contract

@contract(requires=["len(xs) > 0"], ensures=["min(xs) <= result <= max(xs)"], examples=["mean([2, 4]) == 3"])
def mean(xs: list[int]) -> float:
    return sum(xs) / len(xs)
```

Clauses are Python expressions over the parameters (`result` in `ensures`), checked on every call (`VOW_CHECKS=0` turns them off). `vow port F.py` generates inputs from the type annotations (int, float, str, bool, list, tuple, dict, set, Optional, Literal, dataclasses), runs the examples, and plants bugs in each body: a `survivor` is a planted bug the contract does not catch. Python is tested, not proved; write the logic in Vow to get proofs. Survivors can be equivalent mutants, which `vow port` can't detect without a prover, so judge each one.

## Reading a receipt

- `proved N/M`: N obligations hold for every input that meets `requires`.
- `unproved`: the solver could not decide. It is still checked at run time and by tests. A stronger loop `invariant` or a callee `ensures` usually turns it into a proof.
- `REFUTED ... counterexample ... (confirmed by running it)`: a real bug, with the inputs that trigger it.
- `TEST FAILURE ... minimal input`: a contract or obligation broke on that input.
- `survivor L:C: a -> b still meets the contract`: that wrong version passes too. Strengthen `ensures` or add an `example` that the wrong version fails. Ignore a survivor only if it is truly equivalent (for example `/ 2` -> `/ 3` in a midpoint).
- `VACUOUS`: an `ensures` every result meets, or a `requires` no input meets. Either way the contract says nothing.
- `never reach an ensures` / `timed out` / `partial`: the function may not return. Find the loop that does not make progress.
- `CONTRACT WEAKENED-ENSURES` / `STRENGTHENED-REQUIRES`: a contract changed since `vow lock` in a way that lets more programs pass. A human must approve it with `vow lock --accept-weakening`.

## Rules for agents

- Never get a pass by weakening an `ensures`, strengthening a `requires`, deleting an `example`, adding `partial`, or wrapping code in `extern`. If the code can't meet the contract, say which obligation is open and why.
- Write contracts from the task's intent, not from the code you wrote. A contract copied from the body proves nothing.
- Prefer a total function with `Option`/`Result` over a `requires` that callers can't check.
- Make illegal states unrepresentable: a refinement type or struct invariant instead of a comment.
