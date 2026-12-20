# Contract and Lightweight-Verification Tooling by Language (status as of 19 Dec 2026)

> **How the data was gathered.** Version numbers, release dates, Python-version classifiers, wheel availability, Homebrew bottle availability and GitHub activity were pulled live on 2026-12-19 from the PyPI JSON API, npm registry, crates.io API, GitHub REST API (`gh api repos/...`), the Go module proxy and the Homebrew formulae API. Each finding cites the human-readable page that matches those data. Where a fact comes from a doc page I read this session, the doc is cited. Where a well-established fact comes from canonical docs that I did **not** re-fetch this session, it is marked "(canonical docs, not re-fetched)". Treat those as lower confidence.
>
> **Note on mirrors.** Maven Central's solr search returned stale "latest" versions (for example Checker Framework 3.49.5, NullAway 0.12.7, jqwik 1.9.3). GitHub releases show much newer tags (4.5.0, 0.14.4, 1.10.2). GitHub release data is used below and the conflict is noted. In the same way, golang/vuln's GitHub "latest release" (v1.1.4, Jan 2025) is stale next to the Go proxy (v1.11.0, Dec 2026), and mutmut's GitHub release (3.8.0) lags PyPI (3.10.0).

## Python: icontract, deal, CrossHair, Hypothesis, type checkers, beartype, pydantic, ruff, bandit (and which work on 3.13+)

### Takeaway
Python has the richest cheap-verification stack. **CrossHair + Hypothesis (+ the `hypothesis-crosshair` backend), mypy/pyright strict (or the new Rust-based `ty`/`pyrefly`), ruff, and bandit** are all actively released (Dec 2026) and declare support up to Python 3.14/3.15. **icontract** is maintained but slow (last release Jan 2026, classifiers stop at 3.13). **deal**'s runtime contracts and linter still work, but the project has had no release since Nov 2025. Its formal prover (`deal prove` / deal-solver) is self-described as experimental "and always will be", and deal-solver has had no release since 2023. An agent should not rely on it.

### Cited Findings

**Contracts libraries**
- **icontract 2.7.3**, released 2026-01-29. Trove classifiers list Python 3.10, 3.11, 3.12 and 3.13, with no 3.14 or 3.15 classifier. The repo has 422 stars and was last pushed 2026-01-29 (same day as the release), so it is maintained but slow. — [PyPI icontract](https://pypi.org/project/icontract/); [GitHub Parquery/icontract](https://github.com/Parquery/icontract/releases)
- **deal 4.24.6**, released 2025-11-30. `requires_python >=3.8` and no per-version classifiers. 927 stars, last push 2025-11-30, so nothing in about 12.5 months as of Dec 2026. — [PyPI deal](https://pypi.org/project/deal/); [GitHub life4/deal](https://github.com/life4/deal/releases)
- **deal-solver 0.1.2**, released 2023-09-28. This is the Z3 backend for `deal prove`, and it is stale (about 3 years without a release). — [PyPI deal-solver](https://pypi.org/project/deal-solver/)
- deal's prover: `python3 -m deal prove project/`. It treats `deal.pre` as an axiom. It tries to break `deal.post`, `deal.ensure`, `assert`, callees' `deal.pre`, and `deal.raises`. It only handles pure-Python functions and staticmethods whose arguments are all type-annotated. Docs say: "This feature is **experimental** and always will be", "It will work for only 1% of your code but when it does work, it finds actual bugs", and call it "more proof-of-concept". Limits: no mutability, no loops (no loop-invariant support), only built-in types, much of the C-implemented stdlib unsupported, and timeouts on formulas like `a ** x`. — [deal docs: Formal verification](https://deal.readthedocs.io/basic/verification.html)
- deal linter: a built-in flake8 plugin (`python3 -m pip install --user flake8 deal; python3 -m flake8`) or `python3 -m deal lint` (`--json` for machine output). Codes include DEL011 (pre contract error), DEL012 (post contract error), DEL013 ("example violates contract") and DEL021 (raises contract error). Docs warn: "Don't expect it to find much." — [deal docs: Linter (GitHub source)](https://github.com/life4/deal/blob/master/docs/basic/linter.md)

**Symbolic execution**
- **CrossHair (crosshair-tool) 0.0.118**, released 2026-12-11. Classifiers cover 3.10 to 3.15. It ships native macOS arm64 wheels (`macosx_11_0_arm64` and universal2) for cp310 and up, 14 macOS-arm wheels in that release. 1,392 stars, pushed the day of the query. The `0.0.x` version line means it is still pre-1.0. — [PyPI crosshair-tool](https://pypi.org/project/crosshair-tool/); [GitHub pschanely/CrossHair](https://github.com/pschanely/CrossHair/releases)
- CrossHair "is supported only on Python 3.9+ and only on CPython". Install with `pip install crosshair-tool`. The recommended interactive mode is `crosshair watch [directory]`. It "works best when it sits in its own window and thinks about your code", which signals open-ended, time-hungry analysis. — [CrossHair get_started.rst](https://github.com/pschanely/CrossHair/blob/main/doc/source/get_started.rst)
- CrossHair method: it calls functions with symbolic inputs and uses an SMT solver to explore paths. It handles "symbolic lists, dictionaries, sets, and custom mutable objects" and calls itself "the most complete implementation of the idea" for Python. — [CrossHair docs: Introduction](https://crosshair.readthedocs.io/en/latest/introduction.html)
- **hypothesis-crosshair 0.0.33**, released 2026-12-02, classifiers 3.10 to 3.15. This package lets Hypothesis use CrossHair as a backend. — [PyPI hypothesis-crosshair](https://pypi.org/project/hypothesis-crosshair/)
- Not verified this session: CrossHair's `check`/`cover`/`diffbehavior` subcommands, `--per_condition_timeout`, and support for icontract, deal and PEP 316 docstring contracts. These are documented on its "kinds of contracts" page, which I did not fetch. See Gaps.

**Property-based testing**
- **Hypothesis 6.177.1**, released 2026-12-17. `requires_python >=3.11` (it has dropped 3.10). Classifiers cover 3.11 to 3.15. 9,426 stars. — [PyPI hypothesis](https://pypi.org/project/hypothesis/)
- Ghostwriter CLI examples: `hypothesis write gzip`, `hypothesis write --roundtrip json.dumps json.loads`, `hypothesis write --equivalent ast.literal_eval eval`, `hypothesis write --style=unittest --idempotent sorted`, `hypothesis write --binary-op operator.add`, `hypothesis write re.compile --except re.error`. Other flags: `--errors-equivalent` and `--annotate/--no-annotate`. It follows imports and uses type annotations without requiring them. When it cannot infer a strategy it emits `st.nothing()` with a `# TODO:` placeholder. The `write` command needs `black`; the generated test needs only Hypothesis. — [Hypothesis docs: integrations / ghostwriter](https://hypothesis.readthedocs.io/en/latest/reference/integrations.html)

**Static type checkers**
- **mypy 2.5.0**, released 2026-12-16, `>=3.10`, classifiers 3.10 to 3.15. The Homebrew formula has arm64 bottles. — [PyPI mypy](https://pypi.org/project/mypy/); [Homebrew mypy](https://formulae.brew.sh/formula/mypy)
- **pyright 1.1.414** on PyPI, released 2026-09-10. This is the pip wrapper around the Node tool, and its classifiers stop at 3.12. The Homebrew formula is also 1.1.414. — [PyPI pyright](https://pypi.org/project/pyright/); [Homebrew pyright](https://formulae.brew.sh/formula/pyright)
- **basedpyright 1.40.2**, released 2026-10-04, classifiers 3.10 to 3.15. — [PyPI basedpyright](https://pypi.org/project/basedpyright/)
- **ty 1.5.0** (Astral, Rust-based), released 2026-12-17, classifiers 3.10 to 3.15. It has a Homebrew formula with arm64 bottles. — [PyPI ty](https://pypi.org/project/ty/); [Homebrew ty](https://formulae.brew.sh/formula/ty)
- **pyrefly 1.5.3** (Meta), released 2026-12-08. — [PyPI pyrefly](https://pypi.org/project/pyrefly/)

**Runtime type checking and validation**
- **beartype 0.23.1**, released 2026-10-11. `>=3.10`, pure-Python `py3-none-any` wheel (no native build needed), 3,531 stars, pushed the day of the query. — [PyPI beartype](https://pypi.org/project/beartype/); [GitHub beartype](https://github.com/beartype/beartype)
- **typeguard 4.7.0**, released 2026-12-06, classifiers 3.10 to 3.15. — [PyPI typeguard](https://pypi.org/project/typeguard/)
- **pydantic 2.14.4**, released 2026-11-19, classifiers 3.10 to 3.15. — [PyPI pydantic](https://pypi.org/project/pydantic/)

**Lint and security**
- **ruff 0.17.8**, released 2026-12-17, classifiers 3.10 to 3.15, single static binary (Homebrew arm64 bottle, 0 dependencies). — [PyPI ruff](https://pypi.org/project/ruff/); [Homebrew ruff](https://formulae.brew.sh/formula/ruff)
- **bandit 1.9.4**, released 2026-02-25, `>=3.10`, classifiers 3.10 to 3.14, 8,441 stars, repo pushed 2026-12-13. — [PyPI bandit](https://pypi.org/project/bandit/); [GitHub PyCQA/bandit](https://github.com/PyCQA/bandit)

**Python 3.13+ summary**
- Declared support for 3.13 or later: CrossHair, hypothesis-crosshair, Hypothesis, mypy, basedpyright, ty, typeguard, pydantic, ruff and mutmut (classifiers up to 3.15). bandit goes up to 3.14. icontract and cosmic-ray go up to 3.13. deal and beartype declare no per-version classifiers. — PyPI pages linked above.

### Inferences
- **Recommended Python check card (seconds to minutes).** `ruff check --select ALL` (or a curated set), then `mypy --strict` or `pyright`/`basedpyright` strict (`ty check` is a fast first pass), then `bandit -r src -q`, then `pytest` with Hypothesis properties, then a time-boxed `crosshair check <module> --per_condition_timeout=<n>` on functions that carry contracts. Everything except CrossHair finishes in seconds on small modules. CrossHair has to be time-boxed because the docs frame it as a long-running watcher.
- **Contract syntax choice.** Since 2025 icontract has seen more maintenance activity than deal, and both are slow. For an agent, the safest contract encoding is plain `assert` statements plus type hints, with icontract `@require`/`@ensure` decorators when structured contracts are wanted. CrossHair and Hypothesis can exercise both, and nothing breaks if a contracts library goes stale.
- Treat `deal prove` as an optional bonus, never a gate: it handles about 1% of code by its own docs, and its solver package has been frozen since 2023.
- The pyright PyPI classifiers stopping at 3.12 probably reflect stale metadata on a Node wrapper rather than a real limitation, because pyright analyzes code without running under the target interpreter. This is inferred, not verified.

### Gaps
- I did not verify on 3.13/3.14 whether deal's runtime contracts or icontract break, for example through changes to `inspect`/AST handling. Neither project's metadata says, and I found no issue reports this session.
- I did not fetch CrossHair's exact CLI flags (`check`, `cover`, `diffbehavior`, `--analysis_kind`, timeouts), its contract-kinds page, or its documented failure modes (C extensions, nondeterminism, side effects).
- I could not confirm the exact Hypothesis API for selecting the CrossHair backend (believed to be `@settings(backend="crosshair")`). The integrations page I fetched does not cover it.

## TypeScript/JavaScript: tsc strict flags, zod/valibot, fast-check, ts-pattern, ESLint exhaustiveness, neverthrow/Effect

### Takeaway
The biggest 2026 change is **TypeScript 7.0, the native Go port, which shipped as stable on 8 July 2026** (7.1.2 by Dec 2026). It turns `strict` **on by default**, but **7.0 shipped with no compiler API**, so type-aware ESLint (including `switch-exhaustiveness-check`) needs the TypeScript 6 compatibility package. zod 4, valibot 1.x, arktype 3, fast-check 5, ts-pattern 5, Effect 4 and Stryker 10 are all actively released. **neverthrow has had no release since Feb 2025**, so flag it as slowing.

### Cited Findings
- **typescript 7.1.2**, released 2026-12-17 on npm. — [npm typescript](https://www.npmjs.com/package/typescript)
- TS 7.0 was announced 2026-07-08. It "adopts 6.0's new defaults": "`strict` is `true` by default", `module` defaults to `esnext`, and `target` defaults to the latest stable ES version. Deprecated options such as `target: es5` and `moduleResolution: node/node10` are now hard errors. — [TypeScript blog: Announcing TypeScript 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/)
- "While TypeScript 7.0 is here, it does not ship with an API". A new API was expected in 7.1. The workaround is to alias `"typescript": "npm:@typescript/typescript6@^6.0.2"` alongside `"@typescript/native": "npm:typescript@^7.0.2"`, so `npx tsc` runs 7.0 while tools that depend on the API get 6.0. A `tsc6` executable is also provided. — [TypeScript blog: Announcing TypeScript 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/)
- Reported 8x to 12x speedups on full builds, plus new `--checkers`/`--builders`/`--singleThreaded` flags. The beta was 2026-04-21 and the RC 2026-06-18. — [InfoWorld: Go-based TypeScript 7.0 arrives](https://www.infoworld.com/article/4196378/go-based-typescript-7-0-arrives.html); [TypeScript 7.0 Beta announcement](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0-beta/)
- `noUncheckedIndexedAccess` and `exactOptionalPropertyTypes` are **not** part of `strict`. They have to be enabled explicitly; the TS 7.0 post does not mention them changing. — [TypeScript blog: Announcing TypeScript 7.0](https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/) (absence); [TSConfig reference](https://www.typescriptlang.org/tsconfig/#noUncheckedIndexedAccess) (canonical docs, not re-fetched)
- **Schema validation (parse, don't validate):** zod 4.6.7 (2026-10-12, 44.6k stars), valibot 1.6.0 (2026-12-04, 9.2k stars), arktype 3.0.11 (2026-12-18). `@effect/schema` 0.75.5 has not been updated since 2024-10-16; Schema now ships inside the `effect` package. — [npm zod](https://www.npmjs.com/package/zod); [npm valibot](https://www.npmjs.com/package/valibot); [npm arktype](https://www.npmjs.com/package/arktype); [npm @effect/schema](https://www.npmjs.com/package/@effect/schema)
- **fast-check 5.0.1**, released 2026-12-17 (5.4k stars, pushed the day of the query). — [npm fast-check](https://www.npmjs.com/package/fast-check); [GitHub dubzzz/fast-check](https://github.com/dubzzz/fast-check/releases)
- **ts-pattern 5.9.2**, released 2026-10-14 (15.2k stars). Exhaustive matching via `.exhaustive()`. — [npm ts-pattern](https://www.npmjs.com/package/ts-pattern); [GitHub gvergnaud/ts-pattern](https://github.com/gvergnaud/ts-pattern)
- **Result types:** neverthrow 8.2.0, released 2025-02-21. Its repo was last pushed 2026-02-14, so there has been no release in about 22 months. **effect 4.2.1**, released 2026-12-06 (18k stars, active). — [npm neverthrow](https://www.npmjs.com/package/neverthrow); [GitHub supermacro/neverthrow](https://github.com/supermacro/neverthrow); [npm effect](https://www.npmjs.com/package/effect)
- **ESLint 10.17.0** (2026-12-11), **typescript-eslint 8.76.0** (2026-12-14), oxlint 1.98.0 (2026-12-14), Biome 2.6.11 (2026-12-12). — [npm eslint](https://www.npmjs.com/package/eslint); [npm typescript-eslint](https://www.npmjs.com/package/typescript-eslint); [npm oxlint](https://www.npmjs.com/package/oxlint); [npm @biomejs/biome](https://www.npmjs.com/package/@biomejs/biome)
- `@typescript-eslint/switch-exhaustiveness-check` "reports when a `switch` statement over a value typed as a union of literals or as an enum is missing a case ... and does not have a `default` clause". Options: `considerDefaultExhaustiveForUnions` (setting it to false makes the rule stricter, because a `default` can hide newly added union members) and `requireDefaultForNonUnion`. It is a type-aware rule. — [typescript-eslint rule docs (source)](https://github.com/typescript-eslint/typescript-eslint/blob/main/packages/eslint-plugin/docs/rules/switch-exhaustiveness-check.mdx)
- **Stryker (JS/TS mutation testing) 10.2.0**, released 2026-12-18. — [npm @stryker-mutator/core](https://www.npmjs.com/package/@stryker-mutator/core); [GitHub stryker-js](https://github.com/stryker-mutator/stryker-js/releases)

### Inferences
- **Recommended TS check card.** In tsconfig, rely on `strict` (default in 6/7) and add `"noUncheckedIndexedAccess": true`, `"exactOptionalPropertyTypes": true`, `"noImplicitOverride": true` and `"noFallthroughCasesInSwitch": true`. Run `npx tsc --noEmit` (fast with TS 7), then `npx eslint .` with `@typescript-eslint/switch-exhaustiveness-check` and `no-floating-promises`, which needs the TS6-compat alias if the project is on TS 7.x, then `vitest`/`jest` with fast-check properties.
- Encode contracts as a zod/valibot schema at every system boundary (`Schema.parse(input)` returns a typed value, so a failed parse is a contract violation). Inside the code, use assertion functions (`asserts x is T`) or `satisfies never` checks for exhaustiveness. These need no extra dependency.
- For new code, prefer a hand-rolled `Result<T, E>` union or Effect over neverthrow, given neverthrow's release gap. That is a maintenance-risk judgment, not evidence of breakage.

### Gaps
- I could not confirm whether TS 7.1.x (now 7.1.2) has shipped the promised API, or whether typescript-eslint 8.76 works natively against it without the TS6 alias.
- I did not find a verified statement on whether `noUncheckedIndexedAccess` became a default in TS 6/7. The 7.0 post does not mention it, so assume it is still opt-in.

## Rust: clippy, cargo-careful, Miri, Kani, proptest/quickcheck, Prusti, Creusot, Verus, Flux, contracts (and macOS arm64)

### Takeaway
For an agent on a laptop, the practical Rust ladder is: **clippy with restriction lints, then proptest, then `cargo +nightly careful test` and `cargo miri test` (UB detection), then Kani** (bounded model checking with prebuilt binaries for **macOS arm64**, x86_64 Linux and Intel Mac, installed in two commands). Deductive verifiers are all active in Dec 2026 but heavier. **Verus** has weekly binary releases including macOS arm, so it is the most installable. **Prusti** has moved to the `prusti/prusti` org and ships nightly pre-releases but still calls itself a "prototype". **Creusot** needs opam/Why3. **Flux** has no releases or crate and is built from source. None of them is a seconds-scale check for unannotated code.

### Cited Findings
- **Kani 0.68.0** (crate kani-verifier), released 2026-09-16, 2.1M downloads, 3.9k stars, pushed 2026-12-18. — [crates.io kani-verifier](https://crates.io/crates/kani-verifier); [GitHub model-checking/kani](https://github.com/model-checking/kani/releases)
- Kani supported platforms: `x86_64-unknown-linux-gnu`, `x86_64-apple-darwin` and `aarch64-apple-darwin` (Apple Silicon). "Other platforms are either not yet supported or require" a source build, so **aarch64 Linux is not listed**. Install with `cargo install --locked kani-verifier` then `cargo kani setup` (files go to `~/.kani/`, `KANI_HOME` overrides). Single-file usage: `kani test.rs`, which prints `VERIFICATION:- FAILED/SUCCESSFUL`. — [Kani install guide](https://model-checking.github.io/kani/install-guide.html)
- **Miri:** install with `rustup +nightly component add miri`, run with `cargo miri test` / `cargo miri run`, configure with `MIRIFLAGS` (for example `-Zmiri-disable-isolation`). It "has no access to most platform-specific APIs or FFI", has no networking, and "fundamentally cannot ensure that your code is *sound*". — [Miri README](https://github.com/rust-lang/miri)
- **cargo-careful 0.4.10**, released 2026-04-01. Install with `cargo install cargo-careful`, run with `cargo +nightly careful test` / `run`. It rebuilds std with debug assertions plus extra nightly-only UB checks, requires a nightly from the last 3 months, and may install the `rust-src` component. — [cargo-careful README](https://github.com/RalfJung/cargo-careful); [crates.io cargo-careful](https://crates.io/crates/cargo-careful)
- **Property testing and fuzzing:** proptest 1.12.0 (2026-10-10, 295M downloads), quickcheck 1.1.0 (2026-02-10, 87M downloads), bolero 0.13.7 (2026-10-03), arbitrary 1.5.0 (2026-10-06), cargo-fuzz 0.13.2 (2026-06-09). — [crates.io proptest](https://crates.io/crates/proptest); [crates.io quickcheck](https://crates.io/crates/quickcheck); [crates.io bolero](https://crates.io/crates/bolero); [crates.io cargo-fuzz](https://crates.io/crates/cargo-fuzz)
- **contracts crate 0.6.11**, released 2026-10-05, about 2M downloads. It provides `#[requires]`/`#[ensures]`/`#[invariant]` runtime-checked attribute macros. — [crates.io contracts](https://crates.io/crates/contracts)
- **Prusti:** the README says "Prusti is a prototype verifier for Rust". "By default Prusti verifies absence of integer overflows and panics". Specs are pre/postconditions and loop invariants. Binaries are offered "for Ubuntu, Windows, or macOS from a GitHub release", plus the Prusti Assistant VS Code extension. The project has moved to the `prusti/prusti` org; the latest GitHub releases are nightly pre-releases (`v-2026-11-27-1309`, 2026-11-27). The last non-nightly release on the old `viperproject/prusti-dev` repo was 2023-08-22. `prusti-contracts` 0.3.7 is from 2026-11-23. — [Prusti README](https://github.com/viperproject/prusti-dev); [GitHub releases](https://github.com/viperproject/prusti-dev/releases); [crates.io prusti-contracts](https://crates.io/crates/prusti-contracts)
- A third-party listing reports that Prusti Assistant merged "Prusti V2" support on 2026-10-30. This is unconfirmed by primary sources. — [everydev.ai Prusti listing](https://www.everydev.ai/developers/prusti)
- **Creusot v0.16.0**, released 2026-12-02 on GitHub (2k stars). The `creusot-contracts` crate on crates.io shows 0.8.0 (2025-12-09), so crate and tool versions differ. Install: rustup, then opam, then `./INSTALL` from a clone, then `cargo creusot --help`. It translates Rust to Coma and discharges proofs through the Why3 platform. — [Creusot README](https://github.com/creusot-rs/creusot); [crates.io creusot-contracts](https://crates.io/crates/creusot-contracts)
- **Verus**: weekly releases (latest `release/0.2026.12.13.c2ee748`, 2026-12-14), 4.4k stars. It gives "first-tier support to relatively recent OS distributions (MacOS, Windows and Ubuntu)". Prebuilt artifacts include "MacOS 14 (arm)", "MacOS 15 (x86_64)" and "Windows 2022 (x86_64)". Install by downloading the zip from releases and unzipping. The `vstd` crate is published with date-stamped versions (0.0.0-2026-12-13). — [Verus INSTALL.md](https://github.com/verus-lang/verus/blob/main/INSTALL.md); [GitHub verus releases](https://github.com/verus-lang/verus/releases); [crates.io vstd](https://crates.io/crates/vstd)
- **Flux**: "Flux is a refinement type checker for Rust". There are no GitHub releases and no `flux-rs` crate on crates.io (the lookup returned not found). Installation is documented on the project site, and there is an online demo. The repo is active (pushed 2026-12-18, 957 stars). — [Flux README](https://github.com/flux-rs/flux); [Flux docs](https://flux-rs.github.io/flux)
- **cargo-mutants 27.1.0**, released 2026-06-02 (1.3M downloads, 1.4k stars). — [crates.io cargo-mutants](https://crates.io/crates/cargo-mutants)
- Clippy lints `unwrap_used`, `expect_used`, `arithmetic_side_effects`, `indexing_slicing`, `panic` and `todo` sit in the **restriction** group, which must be enabled per lint. `clippy::pedantic` is a separate opt-in group. — [Clippy lint list](https://rust-lang.github.io/rust-clippy/master/index.html) (canonical docs, not re-fetched; my fetch of the lints JSON failed)

### Inferences
- **Recommended Rust check card.** `cargo clippy --all-targets -- -D warnings -W clippy::pedantic -W clippy::unwrap_used -W clippy::expect_used -W clippy::indexing_slicing -W clippy::arithmetic_side_effects -W clippy::panic`, then `cargo test` (with proptest), then `cargo +nightly careful test`, then `cargo miri test` (slow, so scope it to pure-logic crates), then `cargo kani --harness <name>` for small `#[kani::proof]` harnesses with bounded loops.
- Kani is the best "formal" check per minute of setup on macOS arm64. Verus is next, with a binary zip and no build. Prusti binaries exist, but the tool is labelled a prototype and only nightlies have shipped recently. Creusot requires an OCaml/opam toolchain, which is several minutes or more and probably blows the 2-minute budget. Flux needs a source build.
- Miri and cargo-careful need nightly. An agent should install a pinned nightly (`rustup toolchain install nightly --component miri rust-src`) once, then reuse it.

### Gaps
- I did not measure Kani's first-run setup time or download size (`cargo kani setup` downloads a bundle that includes CBMC).
- I did not confirm Kani or Miri support on aarch64 Linux (for example Linux containers on Apple Silicon). Kani's docs do not list it.
- Verus's INSTALL excerpt I saw did not show whether there is a prebuilt Ubuntu/Linux artifact, although it says Ubuntu has first-tier support.
- I could not find a primary-source statement of Prusti "V2" scope or timeline.

## Go: go vet, staticcheck, govulncheck, nilaway, exhaustive, native fuzzing, gopter/rapid

### Takeaway
Go's cheap checks are mature and fast. `go vet`, **staticcheck 2026.2.2**, **govulncheck (x/vuln v1.11.0)**, the **exhaustive** linter (v0.18.0) and native `go test -fuzz` are all current. **nilaway** is active (commits daily) but has no tagged releases and warns that "false positives and breaking changes can happen", so use it as advisory. For property-based testing use **rapid** (v1.3.0, 2026); **gopter** is stale (last tag 2024-04).

### Cited Findings
- **staticcheck 2026.2.2** (module honnef.co/go/tools v0.8.2), released 2026-10-12. Homebrew formula with arm64 bottles. — [GitHub dominikh/go-tools releases](https://github.com/dominikh/go-tools/releases); [Homebrew staticcheck](https://formulae.brew.sh/formula/staticcheck)
- **govulncheck** (golang.org/x/vuln) **v1.11.0**, tagged 2026-12-10 on the Go proxy. The GitHub mirror's "latest release" (v1.1.4, 2025-01-13) is stale. — [pkg.go.dev golang.org/x/vuln](https://pkg.go.dev/golang.org/x/vuln); [GitHub golang/vuln](https://github.com/golang/vuln)
- **nilaway**: there are no tagged releases. The Go proxy `@latest` is pseudo-version `v0.0.0-20261218163438-a228d2ed7b40` (commit 2026-12-18), and the repo has 4k stars. The README says: "NilAway is currently under active development: false positives and breaking changes can happen." Install with `go install go.uber.org/nilaway/cmd/nilaway@latest`, run with `nilaway -include-pkgs="<YOUR_PKG_PREFIX>" ./...`. False positives keep it from being merged as a built-in golangci-lint linter; it can be used as a golangci-lint plugin (>= v1.57.0). — [nilaway README](https://github.com/uber-go/nilaway); [pkg.go.dev go.uber.org/nilaway](https://pkg.go.dev/go.uber.org/nilaway)
- **exhaustive v0.18.0**, tagged 2026-11-29. It checks enum switch exhaustiveness. — [pkg.go.dev github.com/nishanths/exhaustive](https://pkg.go.dev/github.com/nishanths/exhaustive); [GitHub nishanths/exhaustive](https://github.com/nishanths/exhaustive)
- **golangci-lint 2.16.0**, Homebrew with arm64 bottles. — [Homebrew golangci-lint](https://formulae.brew.sh/formula/golangci-lint)
- **rapid v1.3.0** (pgregory.net/rapid), tagged 2026-03-30 with a GitHub release on 2026-04-30, 956 stars. **gopter**: latest tag v0.2.11 (2024-04-03); the repo was pushed 2026-04-20 but has had no release since. — [pkg.go.dev pgregory.net/rapid](https://pkg.go.dev/pgregory.net/rapid); [pkg.go.dev gopter](https://pkg.go.dev/github.com/leanovate/gopter)
- **Gremlins (Go mutation testing) v0.9.2**, released 2026-12-17. — [GitHub go-gremlins/gremlins](https://github.com/go-gremlins/gremlins/releases)
- Native fuzzing, built in since Go 1.18: write `func FuzzXxx(f *testing.F)` and run `go test -fuzz=FuzzXxx -fuzztime=30s`. — [Go Fuzzing docs](https://go.dev/doc/security/fuzz) (canonical docs, not re-fetched)

### Inferences
- **Recommended Go check card.** `go vet ./...`, then `staticcheck ./...`, then `golangci-lint run` with `exhaustive` enabled, then `govulncheck ./...`, then `go test -race ./...`, then `go test -fuzz=FuzzX -fuzztime=20s` on parser-like functions, then `nilaway -include-pkgs=<module> ./...` as non-blocking warnings. All of these are single `go install` commands or Homebrew bottles, so install time is well under 2 minutes.
- Go has no mainstream contracts library. The idiomatic contract is explicit `if !cond { panic(...) }` or returned errors, plus rapid properties that restate the postcondition.

### Gaps
- I did not verify whether golangci-lint 2.x now bundles nilaway natively. The nilaway README still describes the plugin route.

## Java/Kotlin: JML/OpenJML, Checker Framework, Error Prone/NullAway, jqwik, KeY

### Takeaway
On the JVM, the cheap and reliable checks are **Error Prone + NullAway** (compile-time, fast, 2.54.0 / 0.14.4 in Dec 2026), the **Checker Framework** (4.5.0, slower but stronger nullness and other checkers), and **jqwik** (1.10.2) for property tests. **OpenJML** is active (21.0.30, Dec 2026) and installs by unzip with a bundled JDK, but JML annotation effort is high. **KeY 3.0.0** (Jul 2026) is a niche, interactive-heavy prover. For Kotlin, built-in null safety covers much of what NullAway does; PIT's Kotlin plugin is archived.

### Cited Findings
- **Error Prone v2.54.0**, released 2026-12-14 (7.3k stars). **NullAway v0.14.4**, released 2026-11-16 (4.2k stars). — [GitHub google/error-prone releases](https://github.com/google/error-prone/releases); [GitHub uber/NullAway releases](https://github.com/uber/NullAway/releases)
- **Checker Framework 4.5.0**, released 2026-12-01. Maven Central search reported 3.49.5 (2025-06-30), which conflicts with this; the search index looks stale. — [GitHub typetools/checker-framework releases](https://github.com/typetools/checker-framework/releases); contradicted by [Maven Central search](https://search.maven.org/artifact/org.checkerframework/checker)
- **jqwik 1.10.2**, released 2026-10-10 on GitHub (Maven search showed 1.9.3, the same stale-index issue). — [GitHub jqwik-team/jqwik releases](https://github.com/jqwik-team/jqwik/releases)
- **OpenJML 21.0.30**, released 2026-12-07, repo pushed 2026-12-11. The README (partly outdated: it mentions openjdk-17 in 2021) says releases install "simply by unzipping the downloaded release file". It ships `openjml` plus `openjml-java`, a bundled JDK build with the runtime-assertion-checking library, so no separately installed Java is needed. — [GitHub OpenJML releases](https://github.com/OpenJML/OpenJML/releases); [OpenJML README](https://github.com/OpenJML/OpenJML)
- **KeY 3.0.0**, released 2026-07-23 (101 stars, pushed the day of the query). — [GitHub KeYProject/key releases](https://github.com/KeYProject/key/releases)
- **PIT (pitest) 1.31.0**, released 2026-12-14. `pitest/pitest-kotlin` is **archived** (last push 2023-03-01). — [GitHub hcoles/pitest releases](https://github.com/hcoles/pitest/releases); [GitHub pitest-kotlin](https://github.com/pitest/pitest-kotlin)

### Inferences
- **Recommended JVM check card.** Gradle/Maven compile with Error Prone + NullAway (`-XepOpt:NullAway:AnnotatedPackages=<pkg>`), then the Checker Framework Nullness Checker on the touched module if time allows, then jqwik `@Property` tests, then PIT (`mvn org.pitest:pitest-maven:mutationCoverage`) scoped to the changed classes.
- OpenJML's `-esc` (static, Z3-backed) and `-rac` (runtime) modes are the closest JVM analogue to Python's CrossHair plus icontract. The release numbering (21.x) suggests it now tracks Java 21. That is inferred from the version scheme, not stated in the README I read.

### Gaps
- I did not verify OpenJML's macOS arm64 artifact availability, exact `-esc` invocation, or speed.
- I did not check Kotlin-specific contract or verification tools (Kotlin's experimental `contract {}` DSL is a compiler hint, not a runtime check) or the status of detekt.

## C/C++: Frama-C/WP/E-ACSL, CBMC, ESBMC, sanitizers, clang-tidy, libFuzzer

### Takeaway
**CBMC 6.11.0 and ESBMC 8.9 both install as Homebrew arm64 bottles in one command.** That makes bounded model checking of C (and, for ESBMC, C++/Python/Rust/Solidity/Kotlin) the cheapest "formal" option in any language. **Frama-C 34.0** has native macOS ARM `.pkg` installers but is not in homebrew-core; the opam route is long. Sanitizers, clang-tidy and cppcheck are the fast everyday layer, and Homebrew LLVM 23 provides clang-tidy and libFuzzer.

### Cited Findings
- **CBMC 6.11.0**, released 2026-08-21. Homebrew formula with arm64 bottles and 0 dependencies. — [GitHub diffblue/cbmc releases](https://github.com/diffblue/cbmc/releases); [Homebrew cbmc](https://formulae.brew.sh/formula/cbmc)
- **ESBMC v8.9**, released 2026-12-16. `brew install esbmc` (macOS and Linux) "installs `esbmc` together with its bundled SMT solvers (Z3, Bitwuzla)". On Ubuntu: PPA plus `sudo apt install esbmc`. It verifies "single- and multi-threaded C, C++, CUDA, CHERI, Kotlin, Python, Rust, and Solidity programs" for predefined safety properties (bounds, pointer safety, overflow) and user assertions. Its Python frontend uses the CPython 3.10 parser. An experimental `--goto2lean` mode translates programs to Lean 4 theorems. — [ESBMC README](https://github.com/esbmc/esbmc); [Homebrew esbmc](https://formulae.brew.sh/formula/esbmc)
- **Frama-C 34.0** ("Selenium"). macOS ARM and x86 `.pkg` installers (for example `frama-c-macos-arm-34.0-Selenium.pkg`), a Linux `.run` installer (which needs sudo), or opam: `brew install opam gmp; brew install graphviz zmq; opam init --compiler 4.14.1; eval $(opam env); opam install frama-c`. The page notes `opam init` "may take a while". WP, E-ACSL and Eva manuals are linked. — [Frama-C: Get Frama-C](https://frama-c.com/html/get-frama-c.html)
- Frama-C is **not** in homebrew-core (API lookup returned none). The old GitHub `Frama-C/Frama-C-snapshot` mirror was last pushed 2020-10-21; development lives elsewhere. — [Homebrew formulae API](https://formulae.brew.sh/); [GitHub Frama-C-snapshot](https://github.com/Frama-C/Frama-C-snapshot)
- **Homebrew llvm 23.1.7** (arm64 bottles), **cppcheck 2.23.0**, **clang-format 23.1.8**. — [Homebrew llvm](https://formulae.brew.sh/formula/llvm); [Homebrew cppcheck](https://formulae.brew.sh/formula/cppcheck)
- Sanitizers: `-fsanitize=address,undefined` for ASan/UBSan, and libFuzzer via `-fsanitize=fuzzer`. — [Clang AddressSanitizer docs](https://clang.llvm.org/docs/AddressSanitizer.html); [libFuzzer docs](https://llvm.org/docs/LibFuzzer.html) (canonical docs, not re-fetched)

### Inferences
- **Recommended C/C++ check card.** `clang -Wall -Wextra -Werror -fsanitize=address,undefined -g` and run tests, then `clang-tidy file.c -- <flags>` (bugprone-*, cert-*), then `cppcheck --enable=warning,style`, then `cbmc file.c --function f --bounds-check --pointer-check --signed-overflow-check --unwind 10` or `esbmc file.c --overflow --unwind 10` on small functions with `__CPROVER_assume`/`assert` contracts. Use Frama-C WP only if the `.pkg` is pre-installed.
- Apple's Xcode clang is widely reported to lack libFuzzer and LeakSanitizer on macOS. Use Homebrew `llvm` for `-fsanitize=fuzzer`. This is believed correct but was not verified this session.

### Gaps
- I did not verify the Frama-C 34.0 release date, `.pkg` size, or whether WP's default provers (Alt-Ergo/Why3) are bundled in the macOS `.pkg`.
- I did not verify exact CBMC/ESBMC flag spellings against their current `--help`. The flags above are standard but should be checked by the skill at runtime.

## Others: SQL, shell, Swift, C#/.NET, Dafny as a spec sketchpad

### Takeaway
**shellcheck 0.12.0** and **sqlfluff 4.6.1** are current, Homebrew-bottled and second-scale. They are must-runs for shell and SQL output. **Dafny is in an awkward state.** The last stable release is 4.11.0 (Aug 2025), only daily nightlies have shipped since, and the **Homebrew formula was deprecated on 2026-11-10 because it "needs end-of-life .NET 8"**. As a sketchpad, Dafny is still usable via `dotnet tool` or release zips, but `brew install dafny` should not be the documented path. On .NET, nullable reference types are the built-in contract layer; Code Contracts is historical.

### Cited Findings
- **shellcheck 0.12.0**, released 2026-12-03 (40.5k stars), with Homebrew arm64 bottles. — [GitHub koalaman/shellcheck releases](https://github.com/koalaman/shellcheck/releases); [Homebrew shellcheck](https://formulae.brew.sh/formula/shellcheck)
- **sqlfluff 4.6.1**, released 2026-12-17 (10k stars), Homebrew arm64 bottles. — [GitHub sqlfluff releases](https://github.com/sqlfluff/sqlfluff/releases); [Homebrew sqlfluff](https://formulae.brew.sh/formula/sqlfluff)
- **semgrep 1.190.0** (Homebrew, arm64 bottles) is a cross-language pattern and security checker. — [Homebrew semgrep](https://formulae.brew.sh/formula/semgrep)
- **SwiftLint 0.65.1** (Homebrew, arm64 bottles). — [Homebrew swiftlint](https://formulae.brew.sh/formula/swiftlint)
- **Dafny:** the latest stable GitHub release is v4.11.0 (2025-08-25); v4.10.0 was 2025-02-04. NuGet shows nightly builds `4.11.1-nightly-2026-12-19-af90266` and so on. The repo is active (pushed 2026-12-19, 3.75k stars). — [GitHub dafny-lang/dafny releases](https://github.com/dafny-lang/dafny/releases); [NuGet dafny](https://www.nuget.org/packages/dafny)
- The Homebrew `dafny` formula (4.11.0, arm64 bottles) is **deprecated** as of 2026-11-10 with the reason "needs end-of-life .NET 8". — [Homebrew dafny](https://formulae.brew.sh/formula/dafny)
- Homebrew `dotnet` is 11.0.101 and the `dotnet-sdk` cask is 11.0.101. — [Homebrew dotnet](https://formulae.brew.sh/formula/dotnet); [Homebrew cask dotnet-sdk](https://formulae.brew.sh/cask/dotnet-sdk)
- **Stryker.NET 5.2.0**, released 2026-11-29. — [GitHub stryker-net releases](https://github.com/stryker-mutator/stryker-net/releases)
- C# nullable reference types (`<Nullable>enable</Nullable>`, with warnings promoted via `<WarningsAsErrors>nullable</WarningsAsErrors>`) are the compiler-enforced null contract. Microsoft Code Contracts is not supported on modern .NET and its repo is archived. — [Microsoft Learn: Nullable reference types](https://learn.microsoft.com/dotnet/csharp/nullable-references); [GitHub microsoft/CodeContracts](https://github.com/microsoft/CodeContracts) (canonical docs, not re-fetched)

### Inferences
- **Dafny install path for an agent:** Dafny 4.11 targets .NET 8, which has reached end of life, and Homebrew flagged it. The likely working path is installing a .NET 8 runtime alongside .NET 11, then `dotnet tool install --global dafny`, or using the release zip that bundles Z3. Either may take more than 2 minutes, and it is fragile until a stable Dafny on a newer .NET ships. As a "spec sketchpad", Dafny is still the most ergonomic auto-active verifier. For an agent skill, z3-solver via pip (next section) is the cheaper way to check pure arithmetic or logic claims, and CrossHair/Kani/CBMC verify the real code rather than a model of it.
- **Shell and SQL card:** `shellcheck -S warning script.sh`, `sqlfluff lint --dialect <d> file.sql`, and for query plans `EXPLAIN (ANALYZE false)` against a local or ephemeral DB (for example SQLite `EXPLAIN QUERY PLAN`). Plan checks need a database, so they are not purely static.
- **Swift:** Swift 6 language mode makes data-race safety a compile-time check, and SwiftLint covers style and some safety rules. There is no maintained mainstream Swift contracts or verification tool I could confirm.

### Gaps
- I did not verify whether a Dafny 4.12 or 5.x stable release targeting .NET 10/11 is imminent, or the exact current `dotnet tool install` behaviour on .NET 11.
- I found nothing current on Swift-specific formal tools or on SQL-specific verification beyond linting.

## SMT solvers (z3 via pip z3-solver) for checking arithmetic claims directly

### Takeaway
**z3-solver 5.5.0.0 (2026-12-05)** installs via pip as a single `py3-none` macOS arm64 wheel (macOS 13+). Z3 5.5.0 is also a zero-dependency Homebrew bottle. An agent can encode an arithmetic or bit-vector claim ("this index never exceeds len-1 given these preconditions", "this overflow cannot happen for int32") and get a proof or counterexample in milliseconds. cvc5 is not in homebrew-core.

### Cited Findings
- **z3-solver 5.5.0.0** on PyPI, released 2026-12-05. The macOS wheel is `z3_solver-5.5.0.0-py3-none-macosx_13_0_arm64.whl`, which is Python-version independent and needs macOS 13 or later. — [PyPI z3-solver](https://pypi.org/project/z3-solver/)
- **Z3 5.5.0** GitHub release (2026-12-05, 13.2k stars). Homebrew formula `z3` 5.5.0 with arm64 bottles and 0 dependencies. — [GitHub Z3Prover/z3 releases](https://github.com/Z3Prover/z3/releases); [Homebrew z3](https://formulae.brew.sh/formula/z3)
- cvc5 is not available in homebrew-core (API lookup returned none). — [Homebrew formulae](https://formulae.brew.sh/)
- deal's prover and CrossHair both use Z3 underneath, and deal's docs list Z3 modelling limits: no mutability, sets are infinite in Z3, timeouts on non-linear exponentiation. — [deal docs: Formal verification](https://deal.readthedocs.io/basic/verification.html)

### Inferences
- **Pattern for the skill.** Use `pip install z3-solver`, then a 10 to 20 line script that declares `BitVec('x', 32)` (for machine integers) or `Int` (for math integers), asserts the preconditions and the *negation* of the claim, and calls `s.check()`. `unsat` means the claim holds; `sat` gives `s.model()` as a counterexample. Use bit-vectors whenever overflow matters, because `Int` silently assumes unbounded integers.
- Non-linear integer arithmetic can time out (as deal notes). Always set `s.set(timeout=5000)` and treat `unknown` as "not proven".

### Gaps
- I did not check whether z3-solver ships Linux aarch64 wheels for 5.5.0, or the exact meaning of the "5.x" major-version bump compared with 4.x (API breaks, if any).

## Mutation testing (mutmut, cosmic-ray, Stryker, cargo-mutants, PIT) to check that tests and contracts are strong enough

### Takeaway
Every mainstream language has an actively released mutation tester in Dec 2026: **mutmut 3.10.0 / cosmic-ray 8.9.0** (Python), **Stryker 10.2.0** (JS/TS), **Stryker.NET 5.2.0**, **cargo-mutants 27.1.0** (Rust), **PIT 1.31.0** (JVM) and **Gremlins 0.9.2** (Go). Mutation testing is minutes-to-hours on whole projects, so an agent should scope it to the files or functions it just changed.

### Cited Findings
- **mutmut 3.10.0** on PyPI (2026-12-02, classifiers 3.10 to 3.15). The GitHub latest release shows 3.8.0 (2026-09-12), so PyPI is ahead of the GitHub releases. — [PyPI mutmut](https://pypi.org/project/mutmut/); [GitHub boxed/mutmut](https://github.com/boxed/mutmut/releases)
- **cosmic-ray 8.9.0**, released 2026-11-10, classifiers 3.10 to 3.13. — [PyPI cosmic-ray](https://pypi.org/project/cosmic-ray/)
- **Stryker (JS/TS) 10.2.0** (2026-12-18). **Stryker.NET 5.2.0** (2026-11-29). — [GitHub stryker-js](https://github.com/stryker-mutator/stryker-js/releases); [GitHub stryker-net](https://github.com/stryker-mutator/stryker-net/releases)
- **cargo-mutants 27.1.0** (2026-06-02). — [crates.io cargo-mutants](https://crates.io/crates/cargo-mutants)
- **PIT 1.31.0** (2026-12-14). pitest-kotlin is archived. — [GitHub hcoles/pitest](https://github.com/hcoles/pitest/releases); [GitHub pitest-kotlin](https://github.com/pitest/pitest-kotlin)
- **Gremlins (Go) v0.9.2** (2026-12-17). — [GitHub go-gremlins/gremlins](https://github.com/go-gremlins/gremlins/releases)

### Inferences
- **Scoped invocations.** Rust: `cargo mutants --file src/foo.rs --timeout 60`. JS/TS: `npx stryker run --mutate "src/foo.ts"`. Python: mutmut with a paths-to-mutate config, or cosmic-ray with a module path. JVM: PIT `-DtargetClasses=com.x.Foo`. Treat surviving mutants inside contract-bearing functions as evidence that the contracts or properties are too weak, then strengthen the postconditions.
- Using mutation testing as a check on contract strength is a sound heuristic: a contract that no mutant can violate without detection constrains the behaviour. Run times make it a "deep mode" step, not an every-output step.

### Gaps
- I did not verify current CLI flags for mutmut 3.x (its config moved to `pyproject.toml` in 3.x) or cargo-mutants 27's `--file`/`--in-diff` options. The skill should read `--help` at runtime.
- I found no benchmark data on mutation-testing run time for typical agent-sized diffs.
