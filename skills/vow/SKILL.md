---
name: vow
description: Writes code that is proved, not just plausible. Use when writing or changing any function whose correctness matters (algorithms, money, dates, parsing, validation, state machines, data transforms, business rules), and whenever the user asks for verified, proven, contract-checked, bug-free or "Rattle-style" code. Writes the logic in Vow, a contract-first language built for AI agents, runs `vow verify` (z3 proofs, contract-derived property tests, mutation audit of contract strength) and compiles it to plain Python. In other languages, applies the same contract and Rust-style discipline with native tools.
license: Apache-2.0
---

# Vow: verified code by default

You are an AI writing code that people will run without reading every line. Plausible is not enough. This skill moves correctness out of your judgment and into a checker. You state what each function promises, then a solver proves it, random inputs test it, and planted bugs check that the promise is strong enough to catch anything.

Vow is a small Rust-like language that compiles to Python. Contracts (`requires`, `ensures`, `example`) are part of its syntax, and division, indexing and refinements become proof obligations.

## 0. Setup (once per machine)

```bash
vow --version || uv tool install git+https://github.com/Arvinth16/vow || pipx install git+https://github.com/Arvinth16/vow
```

If neither works, say so and fall back to section 5 for the target language.

## 1. Decide where Vow goes

| The code is | Do this |
|---|---|
| Logic in a Python project: pure functions, rules, calculations, parsers, validators | Write it in Vow. `vow build` emits a `.py` module the project imports. |
| Existing Python you are changing but not rewriting | Put `@contract(requires=[...], ensures=[...], examples=[...])` from `vow.port` on the functions you touch and run `vow port FILE.py` (property tests + mutation audit; tested, not proved). |
| Logic in another language | Write the core in Vow as an executable spec and verify it. Then port it, keeping the contracts as asserts and tests (section 5). |
| Glue, UI, IO plumbing, config | Don't use Vow. Apply section 5 in the host language. |

Keep `.vow` sources next to their generated `.py` and commit both. Never edit the generated file. Split larger programs into modules (`use geo::shapes`); verify each module file.

When you change existing code, update the contracts the change request touches so they state the new behaviour, and keep every other contract as it is: the untouched contracts are what catch regressions. Changing a locked contract is a human's decision (section 3).

## 2. The protocol

1. **Contract first, from intent.** Before writing any body, write each function's signature, `requires`, `ensures` and two or three `example`s. Base them on the user's words, not on code you plan to write; a contract copied from the body proves nothing. Cover every outcome: each `Ok`/`Err`/`Some`/`None` case and each boundary.
2. **Make illegal states unrepresentable.** Prefer `type Percent = Int where 0 <= self && self <= 100`, struct `invariant`s, enums and `Result` over comments and runtime `if`s.
3. **Write the body.** Total by default: every `while` needs `decreases`, every recursive function `decreases`, and every `match` must be exhaustive.
4. **Run `vow verify FILE.vow`** and read the whole receipt. Fix in this order: compile errors, then `REFUTED` (a real bug with its inputs), then `TEST FAILURE` (minimal input shown), then `survivor`s, then `unproved`.
5. **Kill survivors.** `survivor 12:9: x -> lo still meets the contract` means a wrong program passes too. Strengthen `ensures` or add an `example` the mutant fails, then re-run. Skip a survivor only if it is equivalent to the original (say why).
6. **Prove what you can.** For `unproved` obligations, add the loop `invariant` or callee `ensures` the solver needs. An unproved obligation is still checked at run time and by tests, so it isn't fatal; list it in your report.
7. **Lock.** When the contracts express the user's intent, run `vow lock FILE.vow`. From then on `verify` fails if a contract gets weaker, including your own later edits, and `vow lock` refuses to re-lock a weaker contract. Never pass `--accept-weakening` and never delete a `.vow.lock` file: both are a human's decision.
8. **Ship.** `vow build FILE.vow` (add `--standalone` for no runtime dependency), wire the module into the project, and run the project's own tests.

Use `vow verify FILE.vow --json` when you want to parse the result. Run `vow explain CODE` for any diagnostic you don't understand. `references/language.md` is the full language reference; read it before writing your first Vow file in a session.

## 3. Non-negotiable rules

- Never get a pass by weakening an `ensures`, strengthening a `requires`, deleting an `example` or `test`, adding `partial`, moving logic into `extern`, or special-casing inputs from the receipt. `vow lock` will catch it, and a reviewer will too.
- Never add a `requires` bound (`n <= 100`, `len(xs) < 50`) to make tests or proofs faster. If `vow verify` times out, report the timeout and leave the contract as the spec says.
- If the code can't meet the contract, or the contract seems wrong, stop. Say which obligation is open and why, and ask. Don't quietly change the goal.
- Your final message must contain the receipt numbers, never just "it works". Use this form: `vow verify: PASS (proved 14/15 obligations, 1 unproved: line 22 loop invariant; property tests 200 inputs per function; audit 96%, 1 equivalent survivor)`.

## 4. Vow in one screen

```vow
type Nat0 = Int where self >= 0                   // refinement: checked everywhere it flows

enum ParseError { Empty, NotANumber(text: Str) }

/// Parse a non-negative integer.
fn parse_count(s: Str) -> Result[Nat0, ParseError]
  ensures match result {
    Ok(n) => parse_int(s) == Some(n),
    Err(ParseError.Empty) => trim(s) == "",
    Err(ParseError.NotANumber(t)) => t == s && trim(s) != "" && unwrap_or(parse_int(s), -1) < 0,
  }
  example parse_count(" 42 ") == Ok(42)
  example parse_count("0") == Ok(0)
  example parse_count("") == Err(ParseError.Empty)
  example parse_count("-1") == Err(ParseError.NotANumber("-1"))
{
  if trim(s) == "" {
    return Err(ParseError.Empty)
  }
  match parse_int(s) {
    Some(n) => if n >= 0 { Ok(n) } else { Err(ParseError.NotANumber(s)) },
    None => Err(ParseError.NotANumber(s)),
  }
}

fn total(xs: List[Int]) -> Int
  ensures result == sum(xs)
{
  var acc = 0
  var i = 0
  while i < len(xs)
    invariant 0 <= i && i <= len(xs) && acc == sum(slice(xs, 0, i))
    decreases len(xs) - i
  {
    acc += xs[i]               // obligation: 0 <= i < len(xs), proved from the invariant
    i += 1
  }
  acc
}
```

- No semicolons. `&&`, `||` and `!`, never `and` or `not`. `f(x)`, never `x.f()`. `else if`. Generics use `[ ]`.
- `let` is immutable and `var` is mutable. Values never change in place: use `push(xs, v)`, `set(xs, i, v)`, or build a new struct literal.
- Absence is `Option` (`Some`/`None`) and failure is `Result` (`Ok`/`Err`), unwrapped with `match` or `?`. There is no null and there are no exceptions.
- Side effects must be declared: `effects [io]`, `[fs]`, `[net]`, `[rand]`, `[time]` or `[env]`. Everything else is pure.
- `/` and `%` on Int are Euclidean, `xs[i]` is bounds-checked, and both are proof obligations.
- `break` and `continue` work in `while` and `for`. At a `continue` the invariants and `decreases` are still checked.
- `hole` marks unwritten code; `vow check` prints its expected type and the variables in scope.

## 5. Same discipline, any language

When Vow doesn't fit, carry its ideas into the host language. `references/other-languages.md` has the per-language commands. In short:

1. Contracts as code. Turn `requires` and `ensures` into asserts or contract decorators at function boundaries. Keep `example`s as unit tests.
2. Property tests from those contracts: Hypothesis, fast-check, proptest, `go test -fuzz` or jqwik. Generate inputs that satisfy `requires` and assert `ensures`.
3. Mutation testing (mutmut, Stryker, cargo-mutants, Gremlins, PIT) on the changed code, to show the tests would catch a planted bug.
4. Rust-style types: parse, don't validate; newtypes for units and IDs; `Result`/`Option` instead of null or sentinel values; exhaustive `match`/`switch` with an `assertNever`; no bare `except`/`catch`; no `unwrap()`/`!`/`any` escape hatches in library code; checked arithmetic and bounds.
5. Strict checkers: `mypy --strict` or `pyright`, `tsc --strict --noUncheckedIndexedAccess`, `clippy -D warnings`, `staticcheck`, `go vet`, or `-Wall -Werror` with sanitizers.
6. Report the evidence as in section 3: which checks ran and what they found.

## 6. When the checker and you disagree

The checker is right about what the code does. You may be right about what the user wants. If a counterexample shows behavior the user would accept, the contract is wrong. Fix the contract and say so explicitly in your reply, so a human sees the change. Don't hide it inside a larger edit.
