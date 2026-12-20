# Vow discipline in other languages

Use this when the code must live in a language other than Vow. The goal is the same as `vow verify`: contracts stated from intent, checked at the boundary, turned into property tests, and the tests mutation-checked. Commands were current in December 2026. Install only what the project already uses or the user agrees to.

## Python

- Contracts: `assert` at boundaries for internal code. For public APIs, raise a typed error, since asserts vanish under `-O`. Use `icontract` (`@require`/`@ensure`) if the project already does. Parse inputs at the edge with `pydantic` or a constructor that validates.
- Types: `mypy --strict` or `pyright --strict` (or `ty check`). Use `NewType` or frozen dataclasses for IDs and units, `X | None` instead of sentinel values, `match` with an `assert_never(x)` default.
- Property tests: Hypothesis.

  ```python
  from hypothesis import given, strategies as st

  @given(st.lists(st.integers()))
  def test_sorted_is_permutation_and_ordered(xs):
      ys = my_sort(xs)
      assert sorted(xs) == ys  # differential check against a trusted oracle
  ```

  `hypothesis write module.func` drafts tests. Symbolic checks of contracts: `crosshair check module.py` (contracts in docstrings or icontract).
- Mutation: `mutmut run --paths-to-mutate src/changed.py`, then `mutmut results`.
- Never: bare `except:`, `except Exception: pass`, returning `None` to signal failure, `# type: ignore` without a reason.

## TypeScript / JavaScript

- `tsconfig`: `"strict": true, "noUncheckedIndexedAccess": true, "exactOptionalPropertyTypes": true`.
- Parse, don't validate: `zod`/`valibot` at every boundary (`Schema.parse(input)`) with branded types for IDs (`z.string().brand<"UserId">()`).
- Exhaustive unions: `switch` with `default: { const _x: never = v; throw new Error(...) }`, or `ts-pattern`'s `.exhaustive()`.
- Errors as values: a `Result` type (Effect, or a 10-line local `type Result<T,E> = {ok:true,value:T}|{ok:false,error:E}`). No `any`, no non-null `!` in library code.
- Property tests: `fast-check`, e.g. `fc.assert(fc.property(fc.array(fc.integer()), xs => isSorted(sort(xs))))`.
- Mutation: `npx stryker run --mutate src/changed.ts`.

## Rust

- Lints: `cargo clippy -- -D warnings -W clippy::unwrap_used -W clippy::expect_used -W clippy::indexing_slicing -W clippy::arithmetic_side_effects`.
- Contracts: `debug_assert!` for internal invariants, and `Result` for every caller error. Use newtypes with private fields plus a `TryFrom` constructor. Don't panic in library code.
- Property tests: `proptest!` with strategies that satisfy preconditions.
- Bounded proofs: Kani (`cargo install --locked kani-verifier && cargo kani setup`) with `#[kani::proof]` harnesses using `kani::any()` and `kani::assume(pre)`. Prebuilt for macOS arm64 and x86-64 Linux.
- UB: `cargo +nightly miri test` for unsafe code.
- Mutation: `cargo mutants --file src/changed.rs`.

## Go

- `go vet ./... && staticcheck ./... && govulncheck ./...`. Add `exhaustive` for enum switches. `nilaway` is advisory only.
- Errors: wrap with `%w` and check every one. No `panic` across package boundaries. Use defined types (`type UserID string`) with constructors.
- Property tests: native fuzzing (`func FuzzX(f *testing.F)`, `go test -fuzz=FuzzX -fuzztime=30s`) or `pgregory.net/rapid`.
- Mutation: Gremlins (`gremlins unleash`).

## Java / Kotlin

- Nullness: NullAway with Error Prone, or the Checker Framework. Kotlin's type system covers this; avoid `!!`.
- Contracts: OpenJML (JML annotations, `openjml --esc`) for critical methods, or `Objects.requireNonNull` and explicit checks at API edges.
- Property tests: jqwik (`@Property`). Mutation: PIT (`mvn org.pitest:pitest-maven:mutationCoverage`).
- Sealed interfaces plus exhaustive `switch` for sum types.

## C / C++

- Build: `-Wall -Wextra -Werror`, and test with `-fsanitize=address,undefined`.
- Bounded model checking: CBMC (`brew install cbmc`, `cbmc file.c --bounds-check --pointer-check --signed-overflow-check`) or ESBMC (`brew install esbmc`).
- Contracts: Frama-C ACSL `/*@ requires ...; ensures ...; */` with `frama-c -wp` for critical functions.
- Fuzz: libFuzzer (`-fsanitize=fuzzer`). Use RAII for every resource in C++, and a single cleanup path in C.

## Any language: the checklist

1. Each function has a written contract: inputs it accepts, the result it promises, the errors it returns.
2. Inputs are parsed once at the boundary into types that can't hold invalid values.
3. Every `match`/`switch` over a closed set is exhaustive, with a compile-time check.
4. Errors are values. Nothing is swallowed, and there are no catch-all handlers.
5. Arithmetic, indexing and division are guarded or proved.
6. Each contract has a property test. The tests kill planted mutants in the changed code.
7. Report the commands run and their results. Never just say "tests pass".
