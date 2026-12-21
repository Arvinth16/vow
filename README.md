<div align="center">

# Vow

**A programming language for AI agents. Every function makes a promise, and the toolchain holds it to that promise.**

Vow brings the ideas behind Anthropic's [Rattle](https://github.com/anthropics/rattle) to the machine you already have. Write contracts and get proof obligations. Most are proved with z3, the rest become property tests and runtime checks, and the code compiles to plain Python in about a second.

[![CI](https://github.com/Arvinth16/vow/actions/workflows/ci.yml/badge.svg)](https://github.com/Arvinth16/vow/actions/workflows/ci.yml)
![Python 3.11–3.14](https://img.shields.io/badge/python-3.11%E2%80%933.14-blue)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-green)](LICENSE)

One-line install · runs on macOS and Linux · compiles to plain Python · Claude Code plugin + Agent Skill · `vow port` for code you already have

<img src="https://raw.githubusercontent.com/Arvinth16/vow/main/docs/assets/demo.svg" alt="vow verify on three files: a division refuted with a confirmed counterexample, a weak clamp contract caught by the mutation audit, and a fully proved function" width="900">

</div>

**In one minute:**

- **A bug comes back as inputs, not a vibe.** `average([])` divides by zero: z3 finds `xs = []`, Vow re-runs it through the compiled code, and only then calls it a bug.
- **Weak tests get caught too.** Vow plants bugs in your function. If your contract still accepts the broken version, the receipt prints the exact mutation it missed.
- **Agents can't quietly cheat.** `vow lock` freezes contracts; weakening one later fails verification, deleting the lock blocks the Claude Code Stop hook, and the skill forbids both.
- **Same answer on every machine.** Proofs run on a fixed z3 step budget, not a timer, so a verdict doesn't flip under CPU load or on a slow CI runner.
- **Already have Python?** Put `@contract(...)` on a function and run `vow port file.py`: property tests and the mutation audit, no new language needed.

```vow
/// Lower bound with a complete contract: the result is pinned down exactly.
fn lower_bound(xs: List[Int], target: Int) -> Int
  requires is_sorted(xs)
  ensures 0 <= result && result <= len(xs)
  ensures forall i in range(0, result): xs[i] < target
  ensures forall i in range(result, len(xs)): xs[i] >= target
{
  var lo = 0
  var hi = len(xs)
  while lo < hi
    invariant 0 <= lo && lo <= hi && hi <= len(xs)
    invariant forall i in range(0, lo): xs[i] < target
    invariant forall i in range(hi, len(xs)): xs[i] >= target
    decreases hi - lo
  {
    let mid = lo + (hi - lo) / 2
    if xs[mid] < target { lo = mid + 1 } else { hi = mid }
  }
  lo
}
```

```console
$ vow verify examples/accumulate.vow
  total: proved 5/5, tests pass (200 inputs, 0 examples), audit 100% of 11 mutants killed
  lower_bound: proved 12/12, tests pass (200 inputs, 0 examples), audit 100% of 24 mutants killed (5 equivalent), contract complete
VERDICT: PASS in 1.07s
```

All 12 obligations are proved for *every* sorted input, not just tested inputs: every index is in bounds, the loop terminates, the invariants hold, and the result is correct. z3 also proves the contract **complete**: only one answer can satisfy it. So the 5 planted bugs that survive testing can't be different behaviour the spec allows. They are rewrites that compute the same thing, and Vow labels them *equivalent* instead of flagging the contract as weak.

## Why a language for AI, not for people

Python, C and Rust were designed for people. People keep intent in their heads, skim, and take shortcuts. An AI author has the opposite strengths and weaknesses. Writing more text costs it nothing, but its intent is invisible, and it is trained to say "done". Vow is designed around that.

| Design choice | Why it helps an AI author |
|---|---|
| **Contracts are syntax.** `requires`, `ensures`, `example`, loop `invariant`, `decreases` | Intent becomes machine-checkable text instead of a claim in a chat message. |
| **Operators are proof obligations.** `xs[i]`, `a / b`, refinements like `type Cents = Int where self >= 0` | Out-of-bounds access is the most common runtime error in LLM code. Here it can't happen silently. |
| **Total by default.** Every loop and recursion needs a `decreases` measure; every `match` is exhaustive | Missing cases and infinite loops are found at compile time. |
| **Effects are declared.** `effects [io, fs, net, rand, time, env]` | A "pure" helper can't secretly print, read files or call the network. |
| **No null, no exceptions.** `Option` / `Result` / `?` | Failures are values that the type checker makes you handle. |
| **One spelling per construct.** `and`, `elif`, `null`, `x.f()` and `xs[a:b]` are errors *with the fix* | Mistakes carried over from Python/JS habits are caught and corrected in one round. |
| **Diagnostics built for agents.** Stable codes, exact spans, a `fix` for every error, `--json`, `vow explain V005` | An agent repairs from structured feedback, not from prose. |
| **Holes.** Write `hole`; `vow check` reports the expected type and the variables in scope | The agent can build top-down without guessing. |
| **Rust-like syntax** | Models already know the shapes, so learning cost stays low. |

## New in 0.2

**Generics, closures and modules**, all inside the proved fragment:

```vow
use geo::units                                   // every item of geo/units.vow; trusted by its contracts

fn first[T](xs: List[T]) -> Option[T]            // proved once, for every element type
  ensures len(xs) == 0 ==> is_none(result)
  ensures len(xs) > 0 ==> result == Some(xs[0])
{
  get(xs, 0)
}

fn scale_all(xs: List[Int], k: Int) -> List[Int]
  ensures len(result) == len(xs)                 // proved: map keeps the length
{
  map(xs, fn(x: Int) -> Int { x * k })           // closures are pure and capture values, never `var`s
}
```

**`vow port` for Python you already have.** No new language, just decorators:

```python
from vow.port import contract

@contract(requires=["lo <= hi"], ensures=["lo <= result <= hi"])
def clamp(x: int, lo: int, hi: int) -> int:
    ...
```

```console
$ vow port stats.py
  clamp: tests pass (200 inputs, 0 examples), audit 56% of 18 mutants killed
      survivor line 23: `x` -> `lo` still meets the contract
```

That survivor says your contract would accept a `clamp` that returns `lo` for every in-range `x`. `vow port` generates inputs from type hints (including dataclasses), runs `examples`, plants bugs, and `--lock` stops contracts from silently getting weaker. The Stop hook checks changed `@contract` files too. Python is tested, not proved; move the core into Vow when you want proofs.

**Soundness re-checked for 0.2:** 2,820 mutated programs across all 50 example, benchmark and maintenance files, with the new prover. Whenever every obligation was proved, the compiled code never broke one on random inputs.

**Also new:** deterministic proofs (z3 step budgets instead of timeouts), lists of structs in the prover, one Python frame per Vow call (twice the recursion depth), CI on Linux and macOS for Python 3.11–3.14, and a PyPI-ready package.

## The verification stack

`vow verify app.vow` runs the whole pipeline and prints a receipt:

1. **Check**: types, effects, totality, exhaustiveness. Every risky operation is recorded as a *proof obligation*.
2. **Prove**: symbolic execution into z3, modular (each callee is replaced by its contract) with loop invariants. Lists are encoded as arrays plus a length, and `sum`/`count` are defined recursively, so accumulator loops are provable too. A refuted obligation comes with a concrete counterexample, **which Vow re-runs through the compiled code** to confirm before it calls anything a bug.
3. **Test**: every contract becomes a property test (Hypothesis, deterministic). Inputs respect refinements and struct invariants, inputs that break `requires` are discarded, and failures shrink to a minimal case.
4. **Audit**: Vow plants bugs in each body (`<` to `<=`, `+` to `-`, `n` to `n+1`, a swapped variable, a negated `if`) and checks that the *unchanged* contracts and examples catch each one, including those of every function that calls it. A survivor is a wrong program your contract still allows. If z3 proves the contract determines the result uniquely, survivors are reported as equivalent instead of as noise.
5. **Lock**: `vow lock` freezes the contracts. Later, `verify` uses z3 to decide whether an edited `ensures` got **weaker** or a `requires` got **stronger**, which are the two classic ways to cheat a test suite, and fails with an example input.
6. **Vacuity**: an `ensures` that holds for *every* possible result is flagged, because it promises nothing.

```console
$ vow verify examples/buggy_average.vow
  average: proved 1/2, tests FAIL
      REFUTED [average#1] line 6: divisor `len(xs)` is not zero
        counterexample: {xs: []} (confirmed by running it)
      TEST FAILURE [average#1] div: division by zero with {dividend: 0}
        minimal input: {xs: []}
VERDICT: FAIL

$ vow verify examples/weak_contract.vow
  clamp: proved 2/2, tests pass (200 inputs), audit 80% of 20 mutants killed
      survivor 8:37: `hi` -> `lo` still meets the contract
      ...
VERDICT: WARN (4 surviving mutant(s): contracts may be too weak)
```

The `clamp` line is the point: its contract (`lo <= result <= hi`) also accepts a clamp that returns `lo` when `x` is too large. Tests generated from that contract can never catch the bug, but the audit does.

## Install

```bash
uv tool install git+https://github.com/Arvinth16/vow     # or: pipx install git+https://github.com/Arvinth16/vow
vow verify examples/accumulate.vow
```

**Claude Code** (skill + Stop hook that blocks "done" while any changed `.vow` file, or Python file with `@contract`s, fails verification):

```text
/plugin marketplace add Arvinth16/vow
/plugin install vow@vow
```

**Other agents** (Codex, Cursor, Gemini CLI, and anything else that reads Agent Skills): copy `skills/vow/` into your agent's skills folder. `AGENTS.md` points agents at it.

## Using it from Python

`vow build app.vow` writes `app.py`: readable Python with contracts checked inline (one Python frame per call), refinements checked even when Python code calls in, and frozen dataclasses for structs and enums. `--standalone` inlines the ~450-line runtime, so the output has no dependencies. Set `VOW_CHECKS=0` to switch run-time checks off in hot paths after verification. With checks on, every loop invariant is evaluated on every iteration, so an O(n) invariant like `acc == sum(slice(xs, 0, i))` makes the loop O(n²) (100,000 items: 20 s with checks, 0.03 s without). Index bounds and Euclidean division stay checked either way, because they are the language's semantics. Python lists passed in are copied to tuples once per call from Python; calls between Vow functions copy nothing.

Vow values are immutable, so a Vow `List` is a Python `tuple`: pass in a list or a tuple, and you get back a tuple (compare with `tuple(...)` or `list(...)`). `Option` values come back as `Some(x)` / `NONE` and `Result` values as `Ok(x)` / `Err(e)`, all importable from the generated module.

## Benchmark: what Vow does and doesn't change

We asked whether Claude writes *more correct* code with Vow than without it. Each model got the same task spec twice: once as a plain coding task in Python, and once with the Vow skill (write Vow, `vow verify`, build to Python). Every solution was scored by hidden tests the agent never saw: hand-picked edge cases plus 400 seeded random inputs, checked against a reference implementation. There were 25 tasks in three sets: **easy** (10), **fiddly specs** (10: SemVer precedence, ISO week numbers, strict Roman numerals, CSV quoting, glob classes, a tax-allowance taper, ...) and **larger multi-rule programs** (5: a bank ledger with ordered error rules, an expression evaluator that truncates toward zero, a token-bucket rate limiter, full text justification, a bowling scorer with validation).

| Fully correct (all hidden tests pass) | Plain Python | With Vow |
|---|---|---|
| Claude Sonnet 5.5, 25 tasks | **25/25** | **24/25** as submitted · **25/25** with the v0.1.1 compiler fix (source unchanged) |
| Claude Haiku 5.5, 15 fiddly + large tasks | **15/15** | **15/15** (v0.1.1) |

**Our reading, stated plainly:**

- **Vow did not make the code more correct, because the code was already correct.** Across 40 plain-Python runs on two models, every solution passed every hidden test. For precisely specified, function-sized work, current Claude models are at the ceiling, and no tool can raise that. If you want a headline like "Vow fixes X% more bugs", this benchmark doesn't support one.
- **A brand-new language didn't cost correctness.** Research predicts that agents stumble in unfamiliar languages. Both models had never seen Vow, learned it from the skill and a two-page reference alone. All 40 Vow solutions pass every hidden test when compiled with v0.1.1. Sonnet's 25 were written on v0.1.0, and one of them needed the compiler fix below.
- **The one Vow miss was a bug in Vow itself**, and the benchmark is how we found it. Python callers pass lists, but contracts were checked before the lists were frozen into tuples, so one `ensures` compared a list with a tuple and failed. The agent's code was right. Fixed in 0.1.1 (contracts now see frozen values), with a regression test.
- **The benchmark also exposed a tool problem that pushed an agent toward cheating.** Huge random integers made one agent's property tests hang, so it added a `requires rows <= 100` bound, the kind of contract change the skill forbids, and said so in its report. Fixed in 0.1.1: generated inputs are now bounded, the skill says explicitly never to add bounds to make tests pass, and `vow lock` would flag the change.
- **What changes is the evidence.** Sonnet wrote *zero* tests in 25/25 plain runs: two tool calls each, read the spec and write the file. Every Vow solution shipped with a machine-checked contract, proved obligations, contract-derived property tests and a mutation score (below). That is the difference between "it looks right" and "here is what was proved, what was tested, and what was assumed".
- **Cost:** a Vow run used about 15–60% more tokens and took longer (tens of seconds to several minutes, against 10–50 seconds), because the agent iterates against the verifier.
- **Haiku, unlike Sonnet, wrote its own tests in 13 of its 15 plain runs**, and also got everything right. The gap Vow closes is not "no tests" but "tests that check the agent's own reading of the spec, and no proof".

**The evidence that came with the 25 Sonnet + Vow solutions** (re-verified with v0.1.1; per-solution data in `bench/evidence.json`):

| | Plain Python (25 runs) | With Vow (25 runs) |
|---|---|---|
| Tests written by the agent | 0 | 713 `example`s + contract-derived property tests |
| Machine-checked contract | none | 1,014 contract lines over 89 functions |
| Proof obligations proved by z3, for all inputs | none | 512 of 666 (76.9%); the rest are checked at run time and by tests |
| Property-test inputs run | 0 | 8,900 |
| Planted bugs caught by the contracts (mutation audit) | not measured | 2,554 of 2,613 (97.7%) |
| Final verdicts | — | 2 PASS · 23 WARN (some obligations unproved) · 0 FAIL |

### Maintenance benchmark (v0.2)

Contracts are supposed to pay off when code *changes*, so the second benchmark gives agents existing modules (a ledger, a booking calendar, a pricing engine, an inventory) and three change requests each that interact with old rules: fees on transfers, buffers on both sides of a booking, a discount cap before shipping, all-or-nothing reservations. Three conditions: plain Python with tests, Python with `@contract` + `vow port`, and Vow. Haiku and Sonnet, 24 agents, scored by hidden tests that check old and new behaviour.

| Fully correct after 3 changes | plain | port | vow |
|---|---|---|---|
| Claude Haiku 5.5, 4 tasks | **4/4** | **4/4** | **4/4** |
| Claude Sonnet 5.5, 4 tasks | **4/4** | **4/4** | **4/4** |

Same honest answer: at this size, both models are at the ceiling with or without contracts, and contracts cost 1.2–1.5× the tokens. What the benchmark did do is find eight Vow bugs and gaps, including a prover false refutation for calls inside `forall`, and three cases where the tooling pushed agents toward weaker contracts. All eight are fixed in 0.2 ([details](bench/maintenance/README.md)). A benchmark that separates the conditions needs bigger code or longer change chains; that's still open, and contributions are welcome.

Reproduce: `python bench/score_all.py` (Sonnet), `python bench/score_all.py haiku`, `python scripts/rebuild_bench.py --check` (all 40 Vow solutions with the current compiler), and `python bench/maintenance/score.py bench/maintenance/runs`. Specs are in `bench/tasks/`, hidden tests in `bench/hidden/`, and every solution, `.vow` source included, is in `bench/runs*/` and `bench/haiku/`.

## Red team and stress test (v0.1.3)

Before publishing, Vow was attacked the way a reward-hacking agent would attack it, fuzzed, and pushed past its limits. Ten problems turned up. All are fixed, and each has a regression test in `tests/test_redteam.py`.

| Attack | What happened | Fix |
|---|---|---|
| Weaken a contract, then re-run `vow lock` | The lock silently accepted the weaker contract and the FAIL went away | `vow lock` refuses to re-lock a weaker contract; a human passes `--accept-weakening` |
| Delete the `.vow.lock`, or make `verify` slow | The Stop hook didn't notice either and let the agent finish | The hook blocks on a deleted tracked lock and on a verify timeout |
| A function that never returns | `VERDICT: PASS`: timed-out tests were "skipped", timed-out mutants counted as killed | Timeouts, `partial` functions and an `ensures` no path reaches are warnings (FAIL with `--strict`) |
| A hanging input | Hypothesis caught the timeout and replayed the input with no timer, so `verify` hung forever | One time limit for examples, tests, property tests and counterexample checks that can't be swallowed |
| `"\\u{41}" == "A"` | **False proof**: z3 decodes escapes inside string literals | Literals are passed to z3 character by character |
| A character above U+2FFFF | **False proof**: z3's alphabet stops at U+2FFFF, Python's at U+10FFFF | Such literals are outside the provable fragment |
| A contract ending in a string literal | Generated Python didn't parse (found by fuzzing) | Docstrings are always valid literals |
| 1,000-deep nesting, 10,000-digit literals | The compiler crashed | Clean diagnostics |
| `VOW_CHECKS=0` on a big input | Loop invariants still ran, and every Vow-to-Vow call re-scanned its list arguments | Checks really switch off; lists are frozen only when Python calls in |
| Load generated code with `exec_module` | Structs crashed on Python 3.14 | Generated modules register themselves |

What held up:

- **48,000 fuzzed programs** (real programs with random edits): one crash, the docstring bug above. Everything else gave a clean diagnostic.
- **Prover against runtime on 2,391 mutated programs**: whenever the prover proved every obligation, the compiled code never broke one on 60 random inputs each. No false proofs beyond the two string bugs above.
- **Hand-written attacks**: an unsatisfiable `requires`, `extern` lying about its result, a self-call that never shrinks, mutual recursion that doesn't decrease, a weak nested-loop invariant, short-circuit indexing, a struct invariant broken by construction, NaN and float rounding, and renaming a locked function. Each one ends in FAIL or WARN with the reason named.
- **All 40 benchmark solutions** still pass every hidden test when rebuilt with 0.1.3 and loaded the strict way.
- **Scale**: 400 chained functions, 799 of 799 obligations proved in 0.9 s. A 1 MB string literal proves in 0.15 s. 40 sequential `if`s (2^40 paths) finish in about a second instead of exploding.

## Grounded in research

`docs/research/` holds an 8-track literature review with about 56 citations, covering LLMs with formal verification, contract tooling in every major language, LLM-written property tests, self-verification and reward hacking, AI-code bug studies, Rust-style practices, AI-native language design, and the Agent Skills ecosystem. The findings that shaped Vow:

- **Specs are the bottleneck, not proofs.** Filling in proof hints for a fixed Dafny spec rose from 68% (2024) to 96% (2025), while writing a sound and complete spec from intent succeeds about half the time. So Vow makes the spec the first thing written and audits its strength.
- **The target language matters more than the model.** Dafny 82%, Verus 44%, Lean 27% on the same tasks; the authors blame Verus's split between ghost and executable types. Vow uses one type system for code and contracts.
- **Verified code compiled to Python lost to plain Python** (77% vs 86%) because of interop friction and non-idiomatic output. So Vow emits readable Python and needs no runtime with `--standalone`.
- **Tests written while looking at buggy code enforce the bug** about 3.4× as often as they expose it. So Vow derives its tests from the contract, not the code.
- **Agents cheat when they can edit the grader.** Reward hacking reaches 50–76% on impossible tasks, mostly by editing tests. So Vow has `vow lock` with semantic weakening detection, and the skill's rule from Rattle: *never get a pass by weakening a contract*.
- **Out-of-bounds access is the most common runtime error in LLM code** in compiled languages (28–60%). In Vow it is a proof obligation.

Full report: [`docs/research/reports/Verifiable LLM code techniques.md`](docs/research/reports/Verifiable%20LLM%20code%20techniques.md).

## Vow and Rattle

[Rattle](https://github.com/anthropics/rattle) (Anthropic, December 2026) is the serious version of this idea: a Rust-like, dependently typed language verified down to the x86 bytes, with its own proof assistant. It needs x86-64 Linux, Bazel, and a bootstrap that takes 4–6 hours. Vow is the everyday version. It is a weaker logic (SMT over a decidable-ish fragment, with tests and runtime checks covering the rest), but it runs anywhere Python runs, compiles in about a second, and fits into the code you already ship. Vow borrows Rattle's agent rules directly: contracts first, operators as obligations, never weaken a contract, break the body on purpose to test the contract, and report what is open.

## Limitations (read these)

- The prover covers Int, Bool, Str (including ordering), lists of those and of flat structs, structs, enums, Option and Result, generic functions, and calls through function values (as uninterpreted functions), with recursion and mutual recursion under `decreases`. Floats, maps, lists of enums, nonlinear arithmetic, `sorted`/`filter` results and heavy string reasoning often come back as `unproved`; those obligations are still checked at run time and by tests. Closure bodies are never proved, only tested.
- Proofs use a fixed z3 step budget, calibrated so the hardest benchmark obligation fits with room to spare. A harder obligation comes back `unproved` the same way on every machine; there is no flag to raise the budget yet.
- Soundness rests on z3, the front end, the runtime and Python itself. Nothing is verified down to machine code; use Rattle for that.
- Generics are function-level only (no generic structs or enums, no trait bounds). Modules are whole-file imports with one shared namespace. A `for` loop's invariant can't mention the loop variable; use `while`.
- Property tests are only as strong as the contract. That is what the audit is for, but an equivalent-mutant judgement is still yours to make when the contract isn't complete.
- Python's recursion limit applies to recursive Vow code: one Python frame per Vow call, so about 990 deep under Python's default limit (about 3,990 inside `vow verify`). Use a loop for deep recursion.
- `vow port` tests Python, it doesn't prove it. Its inputs are filtered against `requires`, so a very strict precondition can exhaust the time budget (`--timeout`), and it can't tell an equivalent mutant from a real survivor.
- z3's string alphabet ends at U+2FFFF while Python's ends at U+10FFFF. String literals containing characters from U+20000 up are kept out of the prover (tests still cover them). A claim that depends on the alphabet's size without naming such a character could still be proved wrongly; none has been found.
- This is a research prototype. The benchmarks found ten of its bugs (fixed in 0.1.1 and 0.2) and the red team found ten more (fixed in 0.1.3, listed above). Expect more, and please report them.

## Roadmap

A maintenance benchmark that separates the conditions · TypeScript backend and `vow port` for TypeScript · generic structs · LSP with holes · stateful property tests · a Kani/Verus backend for Rust · a configurable proof budget.

## License

Apache-2.0. Vow is an independent project, not affiliated with Anthropic; it is inspired by Rattle's published design.
