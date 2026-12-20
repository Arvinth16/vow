# Rust-ideology and type-driven design practices that transfer across languages, and the evidence they reduce bugs (through Dec 2026)

Legend for evidence level: **[E]** peer-reviewed empirical study; **[EV]** empirical but vendor/self-reported, no independent replication; **[I]** incident/postmortem; **[P]** strong practitioner guidance (codified style guides, safety standards); **[O]** opinion/essay; **[L]** language or tool fact. **[PK]** means the claim/URL comes from the researcher's prior knowledge and was NOT re-fetched in this session (Dec 19 2026): verify before quoting verbatim. Everything not marked [PK] was confirmed by search or fetch in this session.

## Q1. What are the practices, defined precisely, and how does each look in Python, TypeScript, Go, Java/Kotlin, C/C++ and Rust?

### Takeaway
Nearly every "Rust discipline" practice reduces to three moves that transfer to any language: (1) push invariants into types at the boundary, so that invalid data or state cannot exist past that point (parse-don't-validate, illegal-states-unrepresentable, newtypes, typestate, Option, exhaustive matching); (2) make failure explicit and local (Result-style errors, no swallowed exceptions, no panics in libraries, checked arithmetic and indexing, every resource released once); (3) make bugs crash loudly and early, while expected operating errors are handled (assertions/contracts, Tiger Style, NASA Power of 10). How strongly a language enforces each move varies a lot. Rust and Kotlin enforce many at compile time. TypeScript and Python enforce them only through a type checker in strict mode. Go and C rely on linters and convention. So the skill must give a language-specific "enforcement lever" for each rule.

### Cited Findings

#### 1. Parse, don't validate (Alexis King, Nov 2019) [O, highly influential]
- **Definition:** A *validator* checks input and throws the knowledge away: it returns `bool`/`void`, and the caller still holds the loose type. A *parser* checks input and returns a more precise type that carries the evidence, e.g. `NonEmpty a` instead of `[a]`, or `Email` instead of `str`. Parse once, at the system boundary. Everything downstream takes the refined type, so it never has to re-check. King names the anti-pattern, where checks are scattered through processing code, "shotgun parsing" (term borrowed from LangSec). — [lexi-lambda.github.io, "Parse, don't validate"](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/) [PK]
- **Python:** `@dataclass(frozen=True) class Email: value: str` plus `def parse_email(raw: str) -> Email` that raises a specific `ValueError` subclass, or returns `Email | ParseError`. At I/O edges use pydantic models / `TypeAdapter`. `typing.NewType("UserId", int)` gives a zero-runtime-cost distinct type, checked only by mypy/pyright. — [Python typing docs, NewType](https://docs.python.org/3/library/typing.html#newtype) [PK]
- **TypeScript:** a schema library (zod `schema.parse` / `safeParse`, valibot, io-ts) at the edge yields a typed value. Combine with branded types so an unparsed `string` cannot be passed where `Email` is required. — [PK; zod docs zod.dev]
- **Go:** a struct with an unexported field plus `func ParseEmail(s string) (Email, error)`. Code outside the package cannot build an `Email{}` with arbitrary contents, except the zero value, which must be treated as invalid or made meaningful. — [L, PK]
- **Java/Kotlin:** a Java `record Email(String value)` whose compact constructor validates and throws. Kotlin `@JvmInline value class Email private constructor(val value: String)` with `companion object { fun parse(s: String): Result<Email> }`. — [Kotlin inline value classes](https://kotlinlang.org/docs/inline-classes.html) [PK]
- **C/C++:** a C++ class with a private constructor and `static std::expected<Email, ParseError> parse(std::string_view)` (C++23). In C, an opaque `struct email` behind a header, with `bool email_parse(const char *s, struct email *out)`. — [cppreference std::expected](https://en.cppreference.com/w/cpp/utility/expected) [PK]
- **Rust:** `impl TryFrom<&str> for Email` / `FromStr`; a newtype with a private field; `serde` deserialization straight into strongly typed structs. Rust API Guidelines C-VALIDATE ("functions validate their arguments") and C-NEWTYPE. — [Rust API Guidelines checklist](https://rust-lang.github.io/api-guidelines/checklist.html) [PK]

#### 2. Make illegal states unrepresentable (Yaron Minsky, Jane Street, "Effective ML", 2010–11) [O/P]
- **Definition:** Model data so that every value the type admits is a legal state. In practice, replace a "product of optionals and booleans" (e.g. `{connected: bool, session_id: str|None, last_ping: float|None}`) with a *sum type*, where each variant carries exactly the fields valid in that state. — [Jane Street blog, "Effective ML Revisited"](https://blog.janestreet.com/effective-ml-revisited/) [PK]
- **Python:** a `Union` of frozen dataclasses (`Connecting | Connected | Disconnected`) consumed with `match`, or `Literal`-tagged `TypedDict`s.
- **TypeScript:** discriminated unions `{kind: "connected"; sessionId: string} | {kind: "disconnected"}`, narrowed by `switch (s.kind)`.
- **Go:** no sum types. Idiom: a "sealed" interface with an unexported marker method plus a type switch. Exhaustiveness comes only from a linter, e.g. `nishanths/exhaustive` for enum-like consts. — [exhaustive linter](https://github.com/nishanths/exhaustive) [PK]
- **Java 17+/Kotlin:** `sealed interface State permits Connecting, Connected, Disconnected` with records (JEP 409); Kotlin `sealed class`/`sealed interface`. — [JEP 409](https://openjdk.org/jeps/409) [PK]; [Kotlin sealed classes](https://kotlinlang.org/docs/sealed-classes.html) [PK]
- **C/C++:** C++17 `std::variant<Connecting, Connected, Disconnected>` with `std::visit`. In C, a tagged union (`enum tag` + `union`) with `switch` and no `default:`, compiled with `-Wswitch-enum`.
- **Rust:** `enum State { Connecting, Connected { session_id: SessionId }, Disconnected }`.

#### 3. Newtypes / branded types [P]
- **Definition:** Give values that share a representation but differ in meaning (UserId vs OrderId, ms vs s, raw vs sanitized HTML) distinct nominal types, so that mixing them is a compile error. Usually zero-cost. Rust API Guidelines C-NEWTYPE ("newtypes provide static distinctions") and C-CUSTOM-TYPE ("arguments convey meaning through types, not `bool` or `Option`"). — [Rust API Guidelines checklist](https://rust-lang.github.io/api-guidelines/checklist.html) [PK]
- **Fallback when no type is used:** TigerBeetle requires units and qualifiers in names, placed last (`latency_ms_max`, not `max_latency_ms`). — [TigerBeetle TIGER_STYLE.md](https://github.com/tigerbeetle/tigerbeetle/blob/main/docs/TIGER_STYLE.md)
- **Python:** `UserId = NewType("UserId", int)` (static only, erased at runtime).
- **TypeScript:** `type UserId = string & { readonly __brand: unique symbol }`, built only by a parse function. The type system is structural, so plain aliases (`type UserId = string`) give no protection.
- **Go:** `type UserID int64` is a distinct defined type. Go never converts implicitly between two named types, though untyped constants still assign freely.
- **Kotlin/Java:** `@JvmInline value class UserId(val raw: Long)`; in Java a single-field `record UserId(long raw)` (heap-allocated until Valhalla).
- **C/C++:** C++ `enum class UserId : uint64_t {}` or a strong-typedef struct; in C a single-member `struct user_id { uint64_t v; }` (a `typedef` alone gives no distinction).
- **Rust:** `struct UserId(u64);` with `#[repr(transparent)]` when FFI matters.

#### 4. Typestate pattern [O/P]
- **Definition:** Encode an object's protocol state in its *type*, so calling an operation in the wrong state (read on a closed file, `send` before `connect`, `build()` before required fields are set) fails to compile. Each transition consumes the old state and returns the new one. The concept is from Strom & Yemini (IEEE TSE 1986). The Rust idiom is described in Cliffle's "The Typestate Pattern in Rust". — [Cliffle](https://cliffle.com/blog/rust-typestate/) [PK]; Strom & Yemini 1986 [PK, citation from memory]
- **Key caveat (inference, high confidence):** typestate is *sound* only with affine/move-only types. In Rust, `fn connect(self) -> Connected` makes the old handle unusable. In every other listed language the old object stays reachable after the "transition", so typestate is best-effort: return new types, never mutate, and optionally add a runtime "consumed" flag plus assertion.
- **TypeScript:** a phantom generic (`Conn<"open">` vs `Conn<"closed">`) or separate interfaces; methods return the next-state type.
- **Kotlin/Java:** a step builder (an interface per step, each returning the next step's interface); separate classes per state.
- **C++:** separate types plus `&&`-qualified transition methods (`Connected connect() &&;`), with clang-tidy `bugprone-use-after-move` to catch reuse. — [PK]
- **Python/Go:** separate classes/structs per state; the type checker catches a wrong-state call only if signatures are precise.

#### 5. Explicit errors (Result/Either) instead of exceptions or sentinel values [P]
- **Definition:** A fallible function's failure modes appear in its signature as a value the caller must handle (`Result<T, E>`), not as an invisible exception path or an in-band sentinel (`-1`, `None`, `""`, `NaN`, `null`) that can be confused with a valid result. Unhandled results are flagged (`#[must_use]`, `[[nodiscard]]`). The Rust Book distinguishes recoverable errors (Result) from unrecoverable bugs (panic). — [Rust Book ch09-03 "To panic! or not to panic!"](https://doc.rust-lang.org/book/ch09-03-to-panic-or-not-to-panic.html) [PK]
- **Python (honest note):** exceptions are idiomatic; wrapping everything in Result fights the ecosystem. The transferable rule: raise *specific* exception classes, document them, catch the narrowest type at the narrowest scope, never use a bare `except:`/`except Exception: pass`, chain with `raise X from e`, and never return `None` to mean "failed". The `returns` library offers `Result`, but it is niche. — [PK]
- **TypeScript:** `type Result<T,E> = {ok: true; value: T} | {ok: false; error: E}` or neverthrow/Effect. Under `useUnknownInCatchVariables` (part of `strict`) a caught value is `unknown` and must be narrowed. — [PK]
- **Go:** `(T, error)` multiple returns; errors are values; wrap with `fmt.Errorf("...: %w", err)` and test with `errors.Is`/`errors.As`. Enforce with `errcheck` and `go vet`. Practitioner sources list the common mistakes: discarding with `_`, returning `nil` inside `if err != nil`, re-checking the wrong `err` variable, missing context. — [Go blog "Errors are values"](https://go.dev/blog/errors-are-values) [PK]; [PVS-Studio, Go error-handling pitfalls (2026)](https://pvs-studio.com/en/blog/posts/go/1371/); [golang issue #24141 (vet check for `return nil` in err block)](https://golang.org/issue/24141); [Red Hat, reused err variables](https://developers.redhat.com/articles/2022/10/17/fix-issues-reusing-go-error-variables); [JetBrains Go error-handling mistakes](https://jetbrains.com/guide/go/tutorials/handle_errors_in_go/common_mistakes)
- **Java/Kotlin:** checked exceptions are the closest built-in analogue; otherwise a sealed `Result` hierarchy. Kotlin has `Result<T>`, but `runCatching` catches every `Throwable`, coroutine `CancellationException` included, so it is a broad catch in disguise. — [PK]
- **C/C++:** C++23 `std::expected<T,E>` plus `[[nodiscard]]`. In C, return an error code, pass the result through an out-parameter, and mark the function `__attribute__((warn_unused_result))`. — [PK]
- **Rust:** `Result<T, E>`, the `?` operator, `thiserror` for libraries and `anyhow` for applications. C-GOOD-ERR ("error types are meaningful and well-behaved"). — [Rust API Guidelines](https://rust-lang.github.io/api-guidelines/checklist.html) [PK]

#### 6. No null: Option/Maybe instead of nullable-by-default references [P]
- **Definition:** Absence is a distinct type (`Option<T>`, `T?`, `T | None`) that the compiler forces you to unwrap. A plain `T` is guaranteed present. Tony Hoare called his 1965 invention of the null reference his "billion-dollar mistake" (QCon 2009). — [InfoQ, Hoare talk](https://www.infoq.com/presentations/Null-References-The-Billion-Dollar-Mistake-Tony-Hoare/) [PK]
- **Python:** `T | None` plus mypy `--strict` / pyright strict, which forces narrowing before use. Return `None` only when absence is a normal, documented outcome, never to signal an error.
- **TypeScript:** `strictNullChecks` (part of `strict`) removes `null`/`undefined` from every type unless declared. Ban non-null assertions `x!` with typescript-eslint `no-non-null-assertion`. — [TS tsconfig strictNullChecks](https://www.typescriptlang.org/tsconfig/#strictNullChecks) [PK]
- **Go:** no Option type. Nil pointers, maps, interfaces and channels all exist, and a nil concrete pointer stored in an interface is `!= nil` (the typed-nil pitfall). Use the comma-ok idiom `v, ok := m[k]` and return `(T, bool)` or `(T, error)`. — [PK]
- **Kotlin:** `T` vs `T?` is enforced by the compiler. Ban `!!` except where documented. Java interop "platform types" (`T!`) are the remaining hole. — [Kotlin null safety](https://kotlinlang.org/docs/null-safety.html) [PK]
- **Java:** `Optional<T>` for return values only, plus JSpecify `@Nullable` annotations and NullAway/Error Prone for compile-time checking. — [PK]
- **C/C++:** use C++ references for non-null, `std::optional<T>` (C++17) for absence, and `gsl::not_null<T*>`. In C, assert non-null at entry; Clang offers `_Nonnull`/`_Nullable` qualifiers. — [PK]
- **Rust:** `Option<T>` (pointer-sized for references, via niche optimization); no null in safe code.

#### 7. Exhaustive pattern matching [L/P]
- **Definition:** A branch over a closed set of cases (enum or sum type) must handle every case, and adding a new case must fail compilation at every unhandled match site. Do not write catch-all `default`/`_`/`else` branches over closed sets, because they silently absorb new variants.
- **TypeScript:** `function assertNever(x: never): never { throw new Error(...) }` in the `default` branch, plus typescript-eslint `switch-exhaustiveness-check`. — [PK]
- **Python 3.10+/3.11+:** `match` plus `case _: assert_never(x)` (`typing.assert_never`, Python 3.11). Pyright reports non-exhaustive matches with `reportMatchNotExhaustive`. — [Python typing.assert_never](https://docs.python.org/3/library/typing.html#typing.assert_never) [PK]
- **Java 21:** a `switch` with patterns over a sealed hierarchy must be exhaustive (JEP 441). **Kotlin:** `when` over a sealed type or enum must be exhaustive (statements too, since Kotlin 1.7). — [JEP 441](https://openjdk.org/jeps/441) [PK]
- **Go:** no compiler check; use the `exhaustive` linter (golangci-lint) and avoid `default:` in enum switches. — [exhaustive](https://github.com/nishanths/exhaustive) [PK]
- **C/C++:** `-Wswitch` / `-Wswitch-enum` (promote to `-Werror`) with no `default:`. `std::visit` with an overload set fails to compile if an alternative is unhandled. — [PK]
- **Rust:** a non-exhaustive `match` is a compile error. Libraries use `#[non_exhaustive]` to reserve the right to add variants. The clippy lint `wildcard_enum_match_arm` (restriction group) flags `_` arms. — [Clippy lint list](https://rust-lang.github.io/rust-clippy/master/index.html) [PK]

#### 8. Ownership/borrowing analogues: immutable by default, single owner of mutable state, aliasing XOR mutability [P]
- **Definition:** Data is immutable unless it must change. Each piece of mutable state has exactly one owner, the only code that mutates it. At any time there is either one mutable reference or any number of read-only references, never both. Transfer ownership explicitly by move or copy at boundaries. Rust enforces this at compile time, and it is what makes data races impossible in safe Rust. — [Rust Book ch16 "Fearless Concurrency"](https://doc.rust-lang.org/book/ch16-00-concurrency.html) [PK]
- **Python:** `@dataclass(frozen=True)`, tuples/`frozenset`, `typing.Final`, and no mutable default arguments. Defensively copy collections received from callers, or accept `Sequence`/`Mapping` (read-only protocols) in signatures.
- **TypeScript:** `readonly` fields, `ReadonlyArray<T>`, `Readonly<T>`, `as const`. These are compile-time only; `Object.freeze` gives a shallow runtime guarantee.
- **Go:** no deep immutability. Pass small structs by value, don't return internal slices or maps (copy them), document ownership, and run tests with `-race`.
- **Java/Kotlin:** records with `List.copyOf` in the constructor; Kotlin `val` and read-only `List` (a read-only *view*, not an immutable list); `kotlinx.collections.immutable`.
- **C/C++:** `const` by default, `std::unique_ptr` for sole ownership, `std::move` to transfer, `std::shared_ptr<const T>` for shared read-only data. In C, put ownership rules in comments and `const`-qualify pointer parameters.
- **Rust:** `let` is immutable; `&T` vs `&mut T`; the borrow checker enforces the rules.

#### 9. RAII / context managers / defer: every resource released exactly once [L/P]
- **Definition:** Tie a resource's lifetime (file, socket, lock, transaction, temp dir) to a scope or owner object, so release happens automatically on every exit path, including early returns and errors, and happens exactly once (no leak, no double-close). Rust's `Drop` gives affine "at most once, automatically" semantics. The API guideline C-DTOR-FAIL says destructors never fail. — [Rust API Guidelines](https://rust-lang.github.io/api-guidelines/checklist.html) [PK]
- **Python:** `with` / `async with`; `contextlib.ExitStack` for dynamic sets. Never rely on `__del__` or garbage collection to close resources.
- **TypeScript (5.2+):** `using` / `await using` declarations (Explicit Resource Management, `Symbol.dispose`); otherwise `try/finally`. — [TS 5.2 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-2.html) [PK]
- **Go:** `defer f.Close()` immediately after a successful open. For *written* files, check the error from `Close`/`Sync`, because `defer` discards it. — [Go blog "Defer, Panic, and Recover"](https://go.dev/blog/defer-panic-and-recover) [PK]
- **Java/Kotlin:** try-with-resources on `AutoCloseable`; Kotlin `.use { }`.
- **C/C++:** C++ RAII destructors, `std::unique_ptr` with a custom deleter, `std::scoped_lock`. In C, use a single-exit `goto cleanup` ladder or GCC/Clang `__attribute__((cleanup))`; a `defer` feature for C is in WG14 technical-specification work [PK, status unverified].
- **Rust:** `Drop`; `MutexGuard`; ownership forbids use-after-close in safe code.

#### 10. No panics in library code; fail fast at boundaries [P/I]
- **Definition:** Library or reusable code returns errors for anything a caller could cause (bad input, I/O failure) and panics or aborts only on internal invariant violations, i.e. bugs. Applications decide policy at the top level. Panics must be documented: C-FAILURE says docs include Errors, Panics and Safety sections. Effective Go says real library functions should avoid `panic`. — [Rust API Guidelines](https://rust-lang.github.io/api-guidelines/checklist.html) [PK]; [Effective Go, panic](https://go.dev/doc/effective_go#panic) [PK]
- **Rust enforcement levers:** clippy restriction lints `unwrap_used`, `expect_used`, `panic`, `indexing_slicing`, `arithmetic_side_effects`. — [Clippy lints](https://rust-lang.github.io/rust-clippy/master/index.html) [PK]
- **Incident [I]:** Cloudflare's global outage on 18 Nov 2025 began at 11:20 UTC; one report puts full recovery at 17:06 UTC, about 6 hours later. A database permission change caused a bot-management feature file to contain duplicate entries and exceed a hard-coded limit in the Rust FL2 proxy. The code returned an `Err`, which a caller `.unwrap()`ed. The resulting panic killed worker threads and produced HTTP 5xx errors network-wide. Customers on the old FL engine instead got silently wrong bot scores (all zero). Cloudflare followed with a "fail small" resilience plan. — [Cloudflare postmortem](https://blog.cloudflare.com/18-november-2025-outage/); [Hackaday summary](https://hackaday.com/2025/11/20/how-one-uncaught-rust-exception-took-out-cloudflare); [Cloudflare "fail small" plan](https://blog.cloudflare.com/fail-small-resilience-plan/); [ITmedia (recovery time)](https://atmarkit.itmedia.co.jp/ait/spv/2511/20/news059.html)
- **Lesson (inference):** memory safety does not prevent logic panics. Panicking on bad *config or data input* is a boundary-validation failure; that input should have been parsed and rejected, with the last-known-good config retained.

#### 11. Checked arithmetic (overflow, division by zero) [L]
- **Definition:** Arithmetic that can overflow, underflow, divide by zero or lose precision must either be proven impossible (bounded types or assertions) or use operations that report the condition: checked, saturating or explicitly wrapping. Never rely on implicit wraparound.
- **Rust:** overflow panics in debug builds and wraps two's-complement in release unless `overflow-checks = true`. Explicit `checked_*`, `saturating_*`, `wrapping_*`, `overflowing_*` methods exist. Integer division by zero always panics. — [Rust Book, integer overflow](https://doc.rust-lang.org/book/ch03-02-data-types.html#integer-overflow) [PK]
- **C/C++:** signed overflow is undefined behavior. Use C23 `<stdckdint.h>` `ckd_add`/`ckd_mul` or `__builtin_*_overflow`, and test with `-fsanitize=undefined,integer`. — [cppreference stdckdint](https://en.cppreference.com/w/c/header/stdckdint) [PK]
- **Java/Kotlin:** `Math.addExact`/`multiplyExact`/`toIntExact` throw `ArithmeticException`; plain `+` wraps silently; integer `/ 0` throws. — [Java Math API](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/lang/Math.html) [PK]
- **Go:** silent wraparound; `math/bits.Add64`/`Mul64` expose carry and overflow; integer division by zero panics at runtime.
- **Python:** `int` is arbitrary precision (no overflow), but NumPy/pandas fixed-width dtypes wrap silently. `ZeroDivisionError` is raised for ints and floats; float overflow gives `inf`.
- **TypeScript/JS:** all `number`s are float64, and integers are exact only up to `Number.MAX_SAFE_INTEGER` (2^53−1). Check with `Number.isSafeInteger`, use `bigint` for money and IDs. `x / 0` gives `Infinity`/`NaN` silently. — [PK]
- **Tiger Style:** use explicitly sized integer types (`u32`) and avoid architecture-dependent `usize`. — [TIGER_STYLE.md](https://github.com/tigerbeetle/tigerbeetle/blob/main/docs/TIGER_STYLE.md)

#### 12. Bounds-checked indexing [L/EV]
- **Definition:** Every index or slice operation is either checked (it fails loudly or returns an Option) or iterates without indices. Unchecked out-of-bounds access must never happen silently.
- **Rust:** `v[i]` panics; `v.get(i)` returns `Option`; prefer iterators, `chunks` and `windows`.
- **C/C++:** C has no checks. C++ `operator[]` is unchecked and `.at()` is checked. Use `std::span` with hardened standard-library modes (libc++ hardening, `_GLIBCXX_ASSERTIONS`). Google reported that retrofitting hardened libc++ across its C++ code cost about 0.3% performance and surfaced over 1,000 bugs. — [Google Security Blog, Nov 2024, "Retrofitting spatial safety to hundreds of millions of lines of C++"](https://security.googleblog.com/2024/11/retrofitting-spatial-safety-to-hundreds.html) [PK, figures from memory: verify]
- **TypeScript:** `noUncheckedIndexedAccess` makes `arr[i]` / `record[k]` typed `T | undefined`. — [TS tsconfig noUncheckedIndexedAccess](https://www.typescriptlang.org/tsconfig/#noUncheckedIndexedAccess) [PK]
- **Python:** `IndexError`/`KeyError` are raised, but negative indices silently wrap (`a[-1]`), so an off-by-one computing `-1` reads the wrong element instead of failing. Slicing never raises. `dict.get` returns `None`, which then flows on.
- **Go:** an out-of-range index panics at runtime; map lookup returns the zero value unless comma-ok is used. **Java/Kotlin:** `ArrayIndexOutOfBoundsException`; Kotlin `getOrNull`/`getOrElse`.

#### 13. Totality (handle all inputs; termination measures) [O/P]
- **Definition:** A total function returns a valid result for *every* value of its declared input type (no partial functions like `head []`, no "can't happen" holes) and always terminates. Achieve it by narrowing the input type (parse-don't-validate, NonEmpty), widening the output type (Option/Result), or both. For termination, give every loop or recursion a decreasing measure or an explicit upper bound. Proof languages check this mechanically: Dafny `decreases`, and totality checking in Lean/Idris/Agda. — [PK]
- **Engineering analogues:** Tiger Style says all loops and queues get a fixed upper bound, and a loop meant never to terminate (an event loop) must be asserted. NASA Power of 10 Rule 2 says all loops need a fixed upper bound. — [TIGER_STYLE.md](https://github.com/tigerbeetle/tigerbeetle/blob/main/docs/TIGER_STYLE.md); [Holzmann, Power of 10](https://spinroot.com/gerard/pdf/P10.pdf) [PK]

#### 14. Functional core, imperative shell (Gary Bernhardt, 2012) [O]
- **Definition:** Decision logic lives in pure functions (values in, values out: no I/O, clock, randomness or global state). A thin outer shell does I/O, calls the core, and executes the decisions it returns. The core is tested with plain values and no mocks; the shell is kept too simple to need many tests. — [Destroy All Software screencast](https://www.destroyallsoftware.com/screencasts/catalog/functional-core-imperative-shell) [PK]
- **Same shape in all six languages:** pass the time, randomness and config in as parameters, return commands/events/data, and keep side effects in `main`, handlers or adapters. This pairs naturally with parse-don't-validate: the shell parses, the core receives refined types.

#### 15. Design by Contract (Bertrand Meyer, Eiffel) [P]
- **Definition:** Every routine states *preconditions* (the caller's obligation), *postconditions* (the supplier's guarantee) and *class invariants*. A contract violation is a **bug** in whichever side broke it, not a condition to handle. Contracts double as executable documentation. — [Eiffel docs, Design by Contract](https://www.eiffel.org/doc/solutions/Design_by_Contract_and_Assertions) [PK]
- **Python:** `assert` statements are *removed* under `python -O`, so never use them for input validation, only for internal invariants. icontract/deal provide decorator contracts. — [Python reference, assert statement](https://docs.python.org/3/reference/simple_stmts.html#the-assert-statement) [PK]
- **Java:** `assert` is disabled unless the JVM runs with `-ea`. Use `Objects.requireNonNull` and explicit throws for preconditions. **Kotlin:** `require()` → `IllegalArgumentException` (precondition), `check()` → `IllegalStateException` (state invariant), `error()`. — [Kotlin exceptions / precondition functions](https://kotlinlang.org/docs/exceptions.html) [PK]
- **C++26:** language contracts `pre`, `post`, `contract_assert` (P2900) were voted into C++26. Before that: `assert`, `gsl::Expects/Ensures`. — [cppreference contracts](https://en.cppreference.com/w/cpp/language/contracts) [PK]
- **TS/Go:** no native support; write explicit guard-plus-throw (TS) or a panic on invariant violation (Go, internal only) via small `invariant()` helpers.
- **Rust:** `assert!`/`debug_assert!` for invariants; preconditions on safe public APIs return `Result`; `unsafe fn` documents preconditions in a `# Safety` section (C-FAILURE).

#### 16. Defensive vs. offensive programming [P]
- **Definition:** *Defensive* programming tolerates unexpected states: default values, catch-and-continue, "just in case" null checks that silently return. *Offensive* programming (assertive, fail-fast) treats unexpected internal states as bugs and crashes immediately, keeping tolerance only at trust boundaries for expected operating errors. TigerBeetle states the split explicitly: assertions detect programmer errors and crash; operating errors are expected and must be handled. It argues assertions "downgrade catastrophic correctness bugs into liveness bugs". — [TIGER_STYLE.md](https://github.com/tigerbeetle/tigerbeetle/blob/main/docs/TIGER_STYLE.md)
- **Rule synthesis (inference):** validate defensively at the edge (parse), then program offensively inside (assert, never silently default).

#### 17. Tiger Style (TigerBeetle) [P]
Verified rules from TIGER_STYLE.md. — [TIGER_STYLE.md](https://github.com/tigerbeetle/tigerbeetle/blob/main/docs/TIGER_STYLE.md)
- Assertion density must *average at least two assertions per function*, covering arguments, return values, pre/postconditions and invariants.
- **Pair assertions:** enforce each property on at least two different code paths, e.g. before writing to disk and after reading back.
- Assert the *positive and negative space*: what you expect and what you don't.
- Prefer compile-time assertions on constants and type sizes.
- Split compound assertions: `assert(a); assert(b);`, not `assert(a and b)`. Express implications as `if (a) assert(b)`.
- **Static allocation:** no dynamic allocation or freeing after initialization (motivations: predictable performance, no use-after-free).
- "Put a limit on everything": bounded loops and queues.
- A hard limit of 70 lines per function.
- All errors must be handled. Split compound conditions into nested if/else. State invariants positively (`index < count`).
- Explicitly sized integers.
- Units placed last in names.
- "Always say why" comments.
- Zero technical debt.
- Explicitly based on NASA's Power of Ten.
- Cites Yuan et al. OSDI 2014 (92% of catastrophic failures stem from mishandled non-fatal errors) as motivation.

#### 18. NASA/JPL "Power of 10" (Gerard Holzmann, IEEE Computer 2006) [P]
— [Holzmann, "The Power of 10: Rules for Developing Safety-Critical Code"](https://spinroot.com/gerard/pdf/P10.pdf) [PK, rule list from memory; widely reproduced]
1. Simple control flow: no `goto`, `setjmp/longjmp` or recursion.
2. All loops have a fixed upper bound.
3. No dynamic memory allocation after initialization.
4. Functions no longer than one printed page (~60 lines).
5. Assertion density of at least 2 per function on average; assertions side-effect-free, with explicit recovery action.
6. Data declared at the smallest possible scope.
7. Check every non-void return value and validate parameters in each function.
8. Limited preprocessor use.
9. Restricted pointers: at most one level of dereference, no function pointers.
10. All compiler warnings on, pedantic, zero warnings, with static analysis run daily.

(Tiger Style rules 2, 3 and 5 are direct descendants of these.)

#### 19. Rust API Guidelines (rust-lang) [P]
Most transferable items. — [Rust API Guidelines checklist](https://rust-lang.github.io/api-guidelines/checklist.html) [PK, IDs from memory]
- C-NEWTYPE and C-CUSTOM-TYPE: use types, not `bool`/`Option` parameters, to convey meaning.
- C-VALIDATE: functions validate arguments.
- C-GOOD-ERR: meaningful error types implementing `Error`.
- C-FAILURE: document Errors, Panics and Safety.
- C-DTOR-FAIL: destructors never fail.
- C-DTOR-BLOCK: destructors that may block have alternatives.
- C-BUILDER: builders for complex construction.
- C-STRUCT-PRIVATE: private fields preserve invariants.
- C-SEALED: sealed traits protect against downstream implementations.
- C-CALLER-CONTROL: the caller decides where to copy and place data.
- C-SEND-SYNC: types are `Send`/`Sync` where possible.
- C-COMMON-TRAITS and C-CONV: conversion and trait conventions.

#### 20. "Fearless concurrency" and lock ordering [L/E]
- **Definition:** In Rust, `Send`/`Sync` traits plus ownership prevent *data races* at compile time, and `Mutex<T>` *owns* the data it protects, so it cannot be accessed without holding the lock. Rust does **not** prevent general race conditions or deadlocks. — [Rust Book ch16](https://doc.rust-lang.org/book/ch16-00-concurrency.html) [PK]; [Rustonomicon, races](https://doc.rust-lang.org/nomicon/races.html) [PK]
- **Transferable rules (P):**
  - "The lock owns the data": in C++ use Clang `GUARDED_BY`/`REQUIRES` thread-safety annotations with `-Wthread-safety` (or `folly::Synchronized`); in Go put the mutex in the same struct as the fields with a comment, and run `-race`; in Java/Kotlin, guard state with one private lock or use confinement.
  - A global, documented lock acquisition order.
  - Never hold a lock across an `await`, I/O or a callback.
  - Prefer message passing or immutable sharing, without assuming it is bug-free (see Q2).
  
  — [Clang Thread Safety Analysis](https://clang.llvm.org/docs/ThreadSafetyAnalysis.html) [PK]
- **Empirical [E]:** Qin et al. (PLDI 2020) manually studied 850 `unsafe` usages and 170 bugs (70 memory-safety, 100 thread-safety) in real Rust programs. Misunderstanding Rust's lifetime rules was a leading cause of memory-safety bugs such as use-after-free, especially when mixed with unsafe code. — [Qin et al., PLDI 2020 (PDF)](https://songlh.github.io/paper/rust-study.pdf); [Alastair Reid summary](https://alastairreid.github.io/RelatedWork/papers/qin:pldi:2020). A related earlier study, "Fearless Concurrency? Understanding Concurrent Programming Safety in Real-World Rust Software" (arXiv 1902.01906), exists; its content was not reviewed in this session. — [arXiv 1902.01906](https://arxiv.org/pdf/1902.01906)

### Inferences
- The practices form a dependency chain a skill can teach in order: **parse at the boundary → refined/newtype values → sum types with exhaustive matching → explicit Result errors → assertions on internal invariants → resource scoping**. Each step only pays off if the earlier ones hold. For example, `assertNever` is useless when the state is a bag of optionals.
- Enforcement levers differ by language, so a portable skill should pair each rule with its *checker*:
  - **Python:** mypy/pyright strict, ruff rules for blind except / bare except / try-except-pass.
  - **TypeScript:** `strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, typescript-eslint `switch-exhaustiveness-check`, `no-explicit-any`, `no-non-null-assertion`.
  - **Go:** `errcheck`, `exhaustive`, `go vet`, `-race`.
  - **Java/Kotlin:** sealed types plus pattern switch, NullAway.
  - **C/C++:** `-Wall -Wextra -Werror -Wswitch-enum`, sanitizers, hardened stdlib, `[[nodiscard]]`.
  - **Rust:** clippy restriction lints (`unwrap_used`, `indexing_slicing`, `arithmetic_side_effects`).
- In languages without move semantics (Python, TS, Go, Java), typestate and "single owner" are conventions, not guarantees. The skill should present them as "return new values, never mutate shared state" rather than promise compile-time safety.
- Python and Java `assert` can be disabled at runtime (`-O`, missing `-ea`), so contract and assertion rules must route *input* checks to explicit raises/throws and keep `assert` for internal invariants only.

### Gaps
- Most per-language idioms above come from prior knowledge of the official docs. Only TIGER_STYLE.md, the Google Android 2025 blog and the listed studies were fetched or confirmed this session. Exact Rust API Guideline IDs, the Holzmann rule wording and the C++26 contracts/hardening status should be re-checked before being quoted verbatim.
- The status of a C `defer` (WG14 technical specification) and of C++26 standard-library hardening as of Dec 2026 was not verified.
- No source was found that formally compares typestate adoption with defect rates. Evidence for typestate is purely design argument [O].

## Q2. What is the evidence (empirical or strong practitioner) that these practices reduce bugs?

### Takeaway
The strongest evidence comes from (a) memory-safe languages and Rust at Google, which is large-scale but vendor-reported, and (b) error-handling failure studies (Yuan et al., OSDI 2014), which show that mishandled errors cause most catastrophic distributed-system failures. Assertion density shows a consistent but *small, correlational* association with fewer defects. Static typing catches roughly 15% of public JS bugs, but whole-project TS-vs-JS comparisons show no lower bug-proneness. Language-level defect studies are fragile, which argues for specific enforced practices rather than "use language X". Practices such as parse-don't-validate, illegal-states-unrepresentable, typestate and functional-core have essentially **no direct empirical defect studies**. They rest on design argument and practitioner consensus.

### Cited Findings

**Assertions / contracts**
- [E] Kudrjavets, Nagappan & Ball (ISSRE 2006) studied two commercial Microsoft components whose developers used assertions systematically. Files with higher assertion density had a statistically significant *lower fault density*, and assertions found a large share of the faults in the bug database. The authors caution that *mandating* assertions would not work; a culture of assertion use is needed. Effective users tended to be experienced engineers. — [Microsoft Research publication page](https://www.microsoft.com/en-us/research/publication/assessing-the-relationship-between-software-assertions-and-code-qualityan-empirical-investigation/); [dblp](https://dblp.org/rec/conf/issre/KudrjavetsNB06); [MSR "Exploding Software-Engineering Myths"](https://www.microsoft.com/en-us/research/blog/exploding-software-engineering-myths/)
- [E] Casalnuovo, Devanbu, Oliveira, Filkov & Ray, "Assert Use in GitHub Projects" (ICSE 2015) studied 69 C/C++ projects (35M LOC). Methods with asserts had significantly fewer defects, but the effect was *small*; only about 4.6% of methods contained asserts. The authors' replication found the negative association significant with a small effect size (<1%). — [paper PDF](https://www.cs.ucdavis.edu/~filkov/papers/assert-main.pdf); [replication PDF](https://caseycas.github.io/pub/papers/assert-rep.pdf)
- [E] Kochhar & Lo (EASE 2017) partially replicated the study on 185 Java projects. An industrial Java telecom study (Counsell et al.) found only *limited* support for the original findings. — [SMU repository](https://ink.library.smu.edu.sg/sis_research/3740); [arXiv 2104.01514, "Assert Use and Defectiveness in Industrial Code"](https://arxiv.org/pdf/2104.01514)
- [P] TigerBeetle requires at least 2 assertions per function on average, paired assertions and crash-on-violation. NASA Power of 10 Rule 5 requires at least 2 per function. These are strong practitioner positions; TigerBeetle publishes no defect-rate data for them. — [TIGER_STYLE.md](https://github.com/tigerbeetle/tigerbeetle/blob/main/docs/TIGER_STYLE.md); [Holzmann P10](https://spinroot.com/gerard/pdf/P10.pdf) [PK]

**Error handling / exceptions**
- [E] Yuan et al., "Simple Testing Can Prevent Most Critical Failures" (OSDI 2014) analysed 198 randomly sampled user-reported failures in 5 data-intensive distributed systems (Cassandra, HBase, HDFS, Hadoop MapReduce, Redis [PK for the system list]):
  - **92%** of catastrophic failures came from incorrect handling of non-fatal errors that the software had explicitly signalled.
  - **35%** were trivial error-handler bugs: the error was ignored, the handler aborted on an overly general exception, or the handler was an empty/TODO stub (some secondary sources say 34%).
  - **58%** could have been caught by simple tests of the error-handling code (57% in some summaries).
  - The authors' checker Aspirator found 143 confirmed or fixed bugs across 9 systems.
  
  — [USENIX OSDI '14](https://www.usenix.org/conference/osdi14/technical-sessions/presentation/yuan); [paper PDF](https://www.eecg.utoronto.ca/~stumm/Papers/Yuan-OSDI-14.pdf); [the morning paper summary](https://blog.acolyer.org/2016/10/06/simple-testing-can-prevent-most-critical-failures/)
- [E] de Pádua & Shang (MSR 2018) studied 3 Java/C# projects and 17 exception-handling anti-patterns. Exception-flow characteristics in the Java projects were significantly related to post-release defects. Most anti-patterns were *not* significant, but some added explanatory power. A secondary review reports that "Dummy Handler" and "Generic Catch" had the strongest relationship with defects (not confirmed against the paper). One project (Umbraco) showed no relationship. — [MSR 2018 page](https://2018.msrconf.org/details/msr-2018-papers/8/Studying-the-relationship-between-exception-handling-practices-and-post-release-defec); [PDF](https://ece.uwaterloo.ca/~wshang/pubs/MSR2018_GUI.pdf); [Never Work in Theory review](https://neverworkintheory.org/2021/09/16/exception-handling-practices-and-post-release-defects.html)
- [P] Go error handling: no peer-reviewed empirical study of Go `if err != nil` bug rates was found. Practitioner sources document recurring bug patterns: ignored errors (`_`), `return nil` inside an error branch, a reused/shadowed `err`, missing wrap context. CodeQL ships a "missing error check" query for Go. — [PVS-Studio 2026](https://pvs-studio.com/en/blog/posts/go/1371/); [golang #24141](https://golang.org/issue/24141); [Red Hat](https://developers.redhat.com/articles/2022/10/17/fix-issues-reusing-go-error-variables); [CodeQL go/missing-error-check](https://codeql.github.com/codeql-query-help/go/go-missing-error-check)
- [I] Cloudflare, 18 Nov 2025: a single `.unwrap()` on an `Err`, triggered by oversized config input, caused a multi-hour global outage. It shows that "explicit errors" fail if the call site converts them back into a panic. — [Cloudflare postmortem](https://blog.cloudflare.com/18-november-2025-outage/); [Hackaday](https://hackaday.com/2025/11/20/how-one-uncaught-rust-exception-took-out-cloudflare)

**Rust / memory safety adoption outcomes**
- [EV] Google Android (Nov 2025 blog):
  - Memory-safety vulnerabilities fell **below 20%** of all Android vulnerabilities in 2025, for the first time.
  - About 5M lines of Rust in the Android platform had one memory-safety vulnerability (CVE-2025-48530, in unsafe Rust in CrabbyAVIF, fixed before release and rendered non-exploitable by the Scudo allocator). That is roughly **0.2 vulns/MLOC, versus roughly 1,000/MLOC historically for C/C++**, a ">1000x" reduction Google calls conservative.
  - Medium and large Rust changes have about a **4x lower rollback rate** than C++, spend about **25% less time in code review**, and need about **20% fewer revisions**.
  - About **4%** of Google's Rust code is inside `unsafe{}`.
  - Net Rust additions roughly matched C++ in 2024 and slightly exceeded it in Q1–Q3 2025.
  
  — [Google blog, "Rust in Android: move fast and fix things" (Nov 2025)](https://blog.google/security/rust-in-android-move-fast-fix-things/)
- [EV] Google (Sep 2024): the memory-safety share of Android vulnerabilities fell from 76% (2019) to 24% (2024). Google attributes this mainly to writing *new* code in memory-safe languages, and observes that vulnerabilities concentrate in new code and decay with code age. — [Google Security Blog, Sep 2024](https://security.googleblog.com/2024/09/eliminating-memory-safety-vulnerabilities-Android.html) [PK]
- [EV] Microsoft MSRC (2019): about 70% of the CVEs Microsoft assigns each year are memory-safety issues. — [MSRC blog, July 2019](https://msrc.microsoft.com/blog/2019/07/a-proactive-approach-to-more-secure-code/) [PK]
- [EV] Google (Lars Bergstrom, Rust Nation UK, Mar 2024): Rust teams were reported as productive as Go teams and more than twice as productive as C++ teams. This was based on internal surveys and rewrite comparisons. — [The Register](https://www.theregister.com/2024/03/31/rust_google_c/) [PK]
- [E] Qin et al. (PLDI 2020): even in Rust, 70 memory-safety and 100 thread-safety bugs were found across real projects. Lifetime misunderstanding, especially combined with `unsafe`, drives memory bugs, so Rust shrinks but does not eliminate these bug classes. — [PDF](https://songlh.github.io/paper/rust-study.pdf); [PLDI 2020 page](https://pldi20.sigplan.org/details/pldi-2020-papers/76/Understanding-Memory-and-Thread-Safety-Practices-and-Issues-in-Real-World-Rust-Progra)
- [E] Tu, Liu, Song & Zhang (ASPLOS 2019) studied concurrency bugs in Docker, Kubernetes, etcd, CockroachDB, BoltDB and gRPC-go. **58% of blocking bugs came from message passing and 42% from shared memory**, contradicting the belief that "share memory by communicating" is inherently safer. — [paper PDF](https://songlh.github.io/paper/go-study.pdf); [the morning paper](https://blog.acolyer.org/2019/05/17/understanding-real-world-concurrency-bugs-in-go/); [bug dataset](https://github.com/system-pclub/go-concurrency-bugs)
- No figures for AWS or Cloudflare Rust adoption outcomes were retrieved this session (see Gaps).

**Null safety**
- [O] Hoare (2009) called null references his "billion-dollar mistake". This is an estimate and rhetoric, not a measurement. — [InfoQ](https://www.infoq.com/presentations/Null-References-The-Billion-Dollar-Mistake-Tony-Hoare/) [PK]
- [EV] The Google Home Android team reported a **33% decrease in NullPointerExceptions** after writing new features in Kotlin, with about 30% of the codebase in Kotlin at the time. NPEs were the most common crash type in Play Console. This is a single case study with no published methodology or baseline. — [Android Developers Blog, July 2020](https://android-developers.googleblog.com/2020/07/Google-home-reduces-crashes.html); [Android developer story](https://developer.android.com/stories/apps/google-home)

**Static typing / TypeScript strictness**
- [E] Gao, Bird & Barr (ICSE 2017): of 400 public JavaScript bugs, TypeScript 2.0 would have detected 58 and Flow 0.30 detected 59, about **15%** each, with large overlap (only 3 unique to each). — [paper PDF](https://discovery-pp.ucl.ac.uk/id/eprint/10064729/1/typestudy.pdf); [the morning paper](https://blog.acolyer.org/2017/09/19/to-type-or-not-to-type-quantifying-detectable-bugs-in-javascript); [Never Work in Theory](https://neverworkintheory.org/2021/09/08/to-type-or-not-to-type.html)
- [E] Bogner & Merkel (MSR 2022) compared 604 GitHub projects (299 JS, 305 TS, more than 16M LOC). TS projects had better code quality and understandability, but their bug-proneness and bug-resolution time were **not significantly lower** than JS. Reducing usage of the `any` type correlated with better quality, though the correlations were small. — [arXiv 2203.11115](https://arxiv.org/abs/2203.11115); [MSR 2022 page](https://conf.researchr.org/details/msr-2022/msr-2022-technical-papers/29/To-Type-or-Not-to-Type-A-Systematic-Comparison-of-the-Software-Quality-of-JavaScript)
- [E] Language-level defect claims are fragile. Ray et al. (FSE 2014) reported small language effects on defects. Berger et al.'s reproduction (TOPLAS 2019) was "only partially successful": it validated one key claim and found most associations did not survive corrected analysis. The original authors published a rebuttal, and Berger et al. replied. — [Berger et al. arXiv 1901.10220](https://arxiv.org/pdf/1901.10220); [Ray et al. rebuttal arXiv 1911.07393](https://arxiv.org/pdf/1911.07393); [Berger et al. Rebuttal² arXiv 1911.11894](https://arxiv.org/pdf/1911.11894)

**Bounds checking / hardening**
- [EV] Google reported that hardened libc++ (bounds-checked `operator[]` etc.) was deployed fleet-wide at about 0.3% average performance cost and found over 1,000 bugs. — [Google Security Blog, Nov 2024](https://security.googleblog.com/2024/11/retrofitting-spatial-safety-to-hundreds.html) [PK, verify figures]

### Inferences
- The best-supported rules for the skill, in order of evidence strength:
  1. Never swallow or over-generalize errors, and test error paths (Yuan et al.: 92% / 35% / 58%).
  2. Use memory-safe constructs; bounds-check indexing (Google Android, hardened libc++).
  3. Use null-safe types (Kotlin case study; TS strictness logic).
  4. Assertions on invariants (two Microsoft components plus GitHub C/C++, but small effect, correlational).
- Gao et al.'s 15% figure is a *lower bound on what plain annotations catch*. Practices like parse-don't-validate and illegal-states-unrepresentable aim to move more bug classes into the type checker's reach, but no study quantifies that extra share.
- Bogner & Merkel's null result for TS-vs-JS, combined with the `any` correlation, suggests that *how strictly* types are used matters more than whether a typed language is used. This supports skill rules about strict flags and banning `any`/`!`/casts, rather than "use TS".
- Tu et al.'s Go findings and the Cloudflare outage are useful counter-evidence. Each "safe" idiom (channels, Result) has its own failure mode (blocking bugs, `.unwrap()`), so the skill should name those failure modes explicitly.

### Gaps
- No TigerBeetle-published defect or assertion-density *outcome* data was found. Tiger Style is a practitioner standard without quantitative evaluation in the sources reviewed.
- AWS (Firecracker, Bottlerocket, S3 ShardStore) and Cloudflare (Pingora) Rust outcome metrics were not retrieved in this session. Microsoft's 2025–26 Rust-in-Windows claims, including widely reported talk of replacing C/C++ by 2030, were not verified.
- No peer-reviewed study of Go `if err != nil` bug rates or of Result-vs-exception defect rates across languages was found.
- No study directly measuring parse-don't-validate, typestate, functional-core/imperative-shell or design-by-contract (outside assertion density) against defect rates was found.
- Kotlin-wide crash-rate claims (e.g. "apps with Kotlin are X% less likely to crash") and Uber NullAway outcome numbers were not verified this session.

## Q3. Which of these practices does an LLM tend to violate by default?

### Takeaway
Large-scale mining of AI-authored commits directly confirms one violation: **broad/generic exception handling** (the #1 code-smell rule), along with `try-except-pass`, unused variables and undefined references. Several other suspected defaults are plausible from practitioner experience but were **not directly measured** in the sources found: returning `None`/sentinels on error, stringly-typed data, unchecked indexing, missing exhaustiveness, `any`/`!`/`unwrap()` escape hatches, and mutable shared state.

### Cited Findings
- [E] Liu, Widyasari, Zhao, Irsan & Lo, "Debt Behind the AI Boom" (arXiv 2603.28592, Mar 2026) mined 304,362 AI-authored commits in 6,275 repos with 100 or more stars. Tools: Copilot, Claude, Cursor, Gemini, Devin. Languages: Python, JS and TS production code. Findings:
  - **484,606** issues introduced: 89.1% code smells, 5.8% runtime bugs, 5.1% security issues.
  - Most frequent smell: **broad exception handling** (41,723; 8.6% of all issues), then unused variables/parameters (5.9%), unused argument (5.0%), shadowed outer variable (4.2%) and protected-member access (4.1%).
  - Top runtime bug: undefined variable or reference (4.8%).
  - Top security rules: subprocess without shell check (0.9%) and **try-except-pass** (0.8%).
  - 24.2% of introduced issues survive at HEAD, including 41.1% of security issues, which were introduced at nearly twice the rate they were fixed.
  - Caveat: the study has **no human baseline**.
  
  — [arXiv 2603.28592](https://arxiv.org/html/2603.28592v1)
- [E] A SonarQube analysis of 4,442 Java assignments generated by five LLMs found generic exception use to be a frequent smell across models. The authors attribute it partly to the model seeing only local context, which makes choosing specific exceptions hard. — [arXiv 2508.14727](https://arxiv.org/pdf/2508.14727)
- [E] Paul, Zhu & Bayley (ICCBDC 2025, extended arXiv 2510.03029) found LLM-generated Java code had more code smells than reference solutions, and the gap widened with task complexity. — [arXiv 2510.03029](https://arxiv.org/html/2510.03029v2); [IEEE CSDL](https://www.computer.org/csdl/proceedings-article/iccbdcs/2025/917400a068/2fL5zuTQa2c)
- [E] A causal analysis of smells in LLM-generated code (arXiv 2511.15817) proposes measurement and mitigation; its details were not reviewed. — [arXiv 2511.15817](https://arxiv.org/abs/2511.15817)
- [I] The kind of LLM-typical anti-pattern behind the Yuan et al. "trivial" failure classes (overly general catch, then abort or log-and-continue) matches the top smell above. — [Yuan et al. OSDI 2014](https://www.usenix.org/conference/osdi14/technical-sessions/presentation/yuan); [arXiv 2603.28592](https://arxiv.org/html/2603.28592v1)

### Inferences
These are suspected LLM defaults mapped to the rule that counters each. None of them except broad except, try-except-pass and unused or undefined names is directly measured in the sources above. Treat them as **[O]**, ranked by the researcher's confidence.
1. **Broad try/except, `except Exception: pass`, log-and-continue** (measured). Rule: catch the narrowest exception at the narrowest scope; re-raise with context; never pass silently. Lint with ruff `BLE001`, `E722`, `S110` / `SIM105` review [PK for rule codes].
2. **Returning `None`/`-1`/`""`/`{}` on failure** instead of raising or returning a Result, so failure becomes indistinguishable from an empty result. Rule: explicit errors; `None` only for documented absence.
3. **Stringly-typed code:** IDs, enums, units, states and money as `str`/`float`/`dict[str, Any]`. Rule: newtypes, `Enum`/`Literal`, dataclasses/pydantic at boundaries, `Decimal`/integer minor units for money.
4. **Validation without parsing:** `if not is_valid(x): raise`, followed by using the raw `x` everywhere and re-checking ad hoc (shotgun parsing). Rule: parse once into a refined type.
5. **Bag-of-optionals state models** (`status: str`, `error: str | None`, `result: X | None`) instead of sum types, plus `if/elif` chains ending in a silent `else`. Rule: tagged unions plus `assert_never`/exhaustive `match`/`when`/`switch`.
6. **Unchecked indexing and lookups** (`items[0]`, `data["key"]`, `arr[i]` with no length check). In TS without `noUncheckedIndexedAccess` these type-check silently. Rule: `.get` with explicit handling, `next(iter(...), default)` with intent, or a length assertion.
7. **Type-system escape hatches:** TS `any`, `as` casts, `!`; Python `# type: ignore`, `cast`; Rust `.unwrap()`/`.expect()` in library paths; Go `_ = err`; Kotlin `!!`. Rule: ban these, or require a justification comment for each (the Bogner & Merkel `any` correlation supports this).
8. **`assert` for input validation in Python/Java** (stripped under `-O` / disabled without `-ea`). Rule: explicit raise for inputs, `assert` for invariants only.
9. **Resource handling outside scopes:** `f = open(...)` without `with`; a missing `defer`; `Close()` errors ignored on writes. Rule: RAII/`with`/`using`/`defer` immediately after acquisition.
10. **Unbounded loops and retries** (`while True` retry with no cap or backoff), plus unchecked arithmetic on money and sizes. Rule: Tiger Style limits on everything; checked or explicit arithmetic.
11. **Shared mutable state and mutable defaults** (module-level dicts, `def f(x=[])`, returning internal lists). Rule: immutability by default, single owner, copy at boundaries.
12. **Low assertion density / no invariant checks:** LLM code tends to be defensive rather than offensive. Rule: about 2 assertions per non-trivial function on preconditions, postconditions and invariants (Tiger Style/NASA), crash on violation, handle operating errors explicitly.

### Gaps
- No study was found that quantifies LLM rates of: returning `None` on error, stringly-typed parameters, unchecked indexing, non-exhaustive matching, `any`/cast usage in TS, or `.unwrap()` in generated Rust. These remain hypotheses for the skill's own eval harness to measure.
- The Liu et al. study lacks a human baseline, so it shows these smells are *frequent* in AI commits, not that they are *more* frequent than in human commits.
- Vendor reports such as SonarSource's 2025 LLM "coding personalities" report and Veracode's 2025 GenAI code security report likely contain relevant per-model rates for resource leaks and error handling, but they were not retrieved or verified in this session.
