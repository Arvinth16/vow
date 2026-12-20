# Programming-Language Design for LLM / AI-Agent Authors (evidence through Dec 2026)

Notes by research sub-agent, 19 Dec 2026. Tags: **[E]** = empirical (measured) evidence; **[O]** = opinion, design argument or vendor claim with no published measurement. GitHub star counts were pulled from the public GitHub API on 19 Dec 2026 unless stated otherwise.

---

## Q1. Which languages do LLMs write most correctly, and why? (multilingual benchmarks, low-resource languages, static typing, type-constrained decoding, Rust studies)

### Takeaway
Two things predict per-language LLM correctness best: how much of the language was in training data, and whether the toolchain gives informative static feedback. Typing helps most when it is (a) standard in the language and (b) fed back into generation or repair. Type-constrained decoding in TypeScript cut compile errors by more than half, but it gives only a few points of functional correctness on synthesis, and it backfires if the constrainer rejects valid programs. Rust is consistently mid-to-low on correctness benchmarks, and agents spend more tokens in Rust and OCaml than in Python.

### Cited Findings

**Multilingual benchmarks**
- [E] MultiPL-E (19 languages, Codex/CodeGen/InCoder) found that "Code generation performance is correlated with language popularity". Codex's Python pass@1 was 45.9%, JavaScript scored about 2.3 points higher (not significant, p=0.43), and Codex was above 40% on C++, Java, TypeScript, PHP, Ruby, Rust, Scala and Lua. Lua ranked 9th despite a tiny GitHub share. Perplexity did not track correctness. — [MultiPL-E (ar5iv)](https://ar5iv.labs.arxiv.org/html/2208.08227)
- [E] MultiPL-E on typing: "We observe no overall effect of type annotations on Codex pass@1 rates" (HumanEval p=0.33; MBPP p=0.23). But "the loss of precise types hurts performance on TypeScript (-2.5%; p<0.001)" when types were replaced with `any`. Removing Python annotations had no significant effect (p=0.23). The authors conclude "informative types are necessary for languages where type annotations are standard." — [MultiPL-E (ar5iv)](https://ar5iv.labs.arxiv.org/html/2208.08227)
- [E] MultiPL-E failure anecdote: Codex often produced Markdown instead of Racket, probably because Racket's `#lang` header looks like a Markdown heading. Surface syntax that collides with common pretraining formats can derail generation. — [MultiPL-E (ar5iv)](https://ar5iv.labs.arxiv.org/html/2208.08227)
- [E] AutoCodeBench (Tencent, Aug 2025; ICLR 2026) has 3,920 problems across 20 languages. Table 4 Pass@1 for Claude Opus 4 (reasoning): Python 40.3, TypeScript 47.2, Rust 38.7, Go 37.2, Java 55.9, Kotlin 72.5, C# 74.9, Elixir 80.3, Racket 68.9, PHP 28.1; average 52.4. Other models: o3-high scored Rust 42.2 and Go 22.0, and Gemini 2.5 Pro scored Rust 24.6. Elixir was the top language for Opus 4, Sonnet 4 and o3. **Caveat:** the authors attribute the low popular-language scores partly to filtering, since simple problems were removed using DeepSeek-Coder-V2-Lite, which leaves harder problems in popular languages. The scores are not a clean measure of language "writability". — [AutoCodeBench](https://arxiv.org/html/2508.09101v1); a separate critique warns against reading language columns as language quality — [blog walkthrough](https://justinhuangai.github.io/posts/autocodebench-large-language-models-are-automatic-code-benchmark-generators/)
- [E] McEval (40 languages, about 16K samples, ICLR 2025) found a large gap between open-source and closed models across many languages. Python-only instruction tuning transfers to other languages. — [McEval](https://arxiv.org/abs/2406.07436); [ICLR slides](https://iclr.cc/media/iclr-2025/Slides/29445.pdf). Per-language numbers were not retrieved (see Gaps).
- [E] "LLMs Love Python" (Twist et al., 2025): all LLMs studied showed a significant bias toward Python as their preferred language. Language and library recommendations were inconsistent with what the models actually used, and NumPy was used unnecessarily in up to 48% of cases. The authors argue this bias blocks newer languages. — [arXiv 2503.17181](https://arxiv.org/abs/2503.17181)
- [E] "Matthew Effect of AI Programming Assistants" (Sept 2025, rev. Feb 2026): mainstream languages and frameworks achieve significantly higher success rates than niche ones, and current models add "a non-negligible productivity friction for niche technologies." The abstract gives no numbers. — [arXiv 2509.23261](https://arxiv.org/abs/2509.23261)

**Low-resource languages**
- [E] MultiPL-T (Cassano et al., OOPSLA 2024) translated Python training functions into Racket, OCaml, Lua, Julia and R with an LLM, kept only test-validated translations, and fine-tuned StarCoderBase and Code Llama on them. This gave state-of-the-art results for those languages. Gains were largest after one epoch for the lowest-resource languages (Racket, OCaml). Self-instruct alone failed because "LLM-generated programs are of poor quality," and fine-tuning on unvalidated Racket data gave poor results. — [MultiPL-T](https://arxiv.org/html/2308.09895v6)
- [E] "No Resource, No Benchmarks, No Problem?" (Giagnorio, Martin-Lopez, Bavota; arXiv June 2026, accepted TSE) built three benchmarks on two recent languages with almost no training data. Further pre-training gave the largest gains but damaged instruction-following when applied to instruct models. The best recipe was to further pre-train the base model and then transfer instruction-following via a weight diff. Search coverage described MoonBit as one of the "no-resource" languages; the abstract does not name the languages. — [arXiv 2606.16827](https://arxiv.org/abs/2606.16827)

**Agents across languages (token cost)**
- [E] "The Best Programming Language for Tokenmaxxing" (Wu, Anderson, Guha; Northeastern; v2 Oct 2026) ran mini-swe-agent on a 100-problem LiveCodeBench subset in Python, Java, Rust and OCaml, giving 2,000 sessions. Models were Qwen3.6-35B-A3B, Gemma-4-26B-A4B, GLM-5.2, GPT-5.5 and Claude-Sonnet-4.6. Python was cheapest for every model and OCaml most expensive for every model, at 1.28–1.69× Python's tokens after difficulty controls. Rust cost 1.07× (Gemma, not significant), 1.20× (Qwen) and 1.57× (GLM). Language had little effect on accuracy, except that Gemma was much worse on OCaml. In unfamiliar languages, agents "repeatedly produce non-compiling solutions," revise solutions that already pass, distrust the given tests, and sometimes prototype in Python first. The authors hypothesise training-data familiarity as the cause: The Stack v2 has about 200 GB each of Java and Python but about 12 GB of Rust. — [arXiv 2607.22807v2](https://arxiv.org/html/2607.22807v2)

**Static typing and type-constrained decoding**
- [E] Mündler, He, Wang, Sen, Song, Vechev, "Type-Constrained Code Generation with Language Models" (PLDI 2025, ETH/Berkeley), constrains TypeScript decoding with a prefix automaton for the type system. Models were Gemma 2 2B/9B/27B, DeepSeek Coder 33B, CodeLlama 34B and Qwen2.5 32B (instruct). On average, 94% of compile errors were type-check failures, not syntax errors. Only 9.0% (HumanEval) and 4.9% (MBPP) of non-compiling outputs were syntax errors, which caps what grammar-only constraining can fix. Type constraining cut compile errors by 75.3% on HumanEval and 52.1% on MBPP (synthesis and translation averaged). For example, Qwen2.5 32B HumanEval synthesis errors fell from 17 to 2. Pass@1 gains, relative: +3.5% synthesis, +5.0% translation, +37.0% repair. Examples: Qwen2.5 32B HumanEval synthesis 79.6→81.8; Gemma 2 2B repair 11.6→20.9. The fraction of non-compiling programs that got repaired rose by 53.7% on average. Median runtime overhead was +39.1% (HumanEval) and +52.1% (MBPP). The method covers a TypeScript subset only (the TS compiler is 427k LOC). — [arXiv 2504.09246](https://arxiv.org/abs/2504.09246); [PLDI page](https://pldi25.sigplan.org/details/pldi-2025-papers/25/Type-Aware-Constraining-for-LLM-Code-Generation); [ETH SRI](https://eth-sri.github.io/publications/muendler2025typeawareconstraint)
- [E] Counter-evidence: "When Constraints Backfire" (Biagiola, Cesario, Di Grazia, Zakhour, Salvaneschi; June 2026, rev. Dec 2026) tested 7 LLMs, 2 languages and 3 benchmarks. When the constrainer is **incomplete** (rejects some valid programs), constrained decoding cuts functional correctness by up to 81% relative to unconstrained decoding, because it pushes the model into low-probability regions and timeouts. With a **complete** constrainer, it improves correctness by up to 54%. The authors conclude "alignment, not constraining per se" determines the benefit. — [arXiv 2606.21619](https://arxiv.org/abs/2606.21619)
- [E] A mining study of AI-agent pull requests in TypeScript found agents about 9× more likely than humans to use `any`, i.e. to escape the type system. — [arXiv 2602.17955](https://arxiv.org/html/2602.17955)
- [E, correlational] GitHub Octoverse 2025: in Aug 2025 TypeScript became the most-used language on GitHub by monthly contributors (2,636,006), overtaking Python. GitHub attributes this partly to AI-assisted development favouring stricter type systems. Python still led new AI repositories (582k vs 86k). — [GitHub Octoverse 2025](https://github.blog/news-insights/octoverse/octoverse-a-new-developer-joins-github-every-second-as-ai-leads-typescript-to-1/)
- [E] Krishnamurthi and Flatt (June 2026; details in Q5) found type-error feedback beat test-failure-only feedback for an agent: 33.5% fix rate untyped vs 41.7–52.8% typed for qwen2.5-coder:14b. — [arXiv 2606.01522](https://arxiv.org/html/2606.01522v1)

**Rust-specific**
- [E] RustEvo² (Mar 2025): 588 API changes across Rust 1.71–1.84, 10 models. Claude-3.7-Sonnet led at 65.3% Pass@1, o1-mini scored 57.5% and GPT-4o 55.4%. Models were weakest on behavioural changes (38.0%) and deprecations (40.4%). RAG over change docs helped. — [arXiv 2503.16922](https://arxiv.org/abs/2503.16922)
- [E] RustAssistant (Microsoft Research, ICSE 2025; GPT-4) iterates between the LLM and rustc to fix compile errors. It reached about 74% on real-world GitHub compile errors, 92.59% on micro-benchmarks and 72% on Stack Overflow programs. It also fixed 75% of Clippy errors, about 2.4× Clippy's own auto-fix. — [arXiv 2308.05177](https://arxiv.org/abs/2308.05177); [MSR page](https://www.microsoft.com/en-us/research/publication/rustassistant-using-llms-to-fix-compilation-errors-in-rust-code/)

### Inferences
- Training-data mass dominates, so a brand-new language starts as "no-resource". Expect higher token cost and more non-compiling first drafts (Wu et al.), however good the design. Borrowing Rust/TypeScript surface syntax plausibly reuses those priors. This is consistent with Elixir, Kotlin and C# scoring well while being syntactically conventional, but it is not proven.
- Rust's mid-to-low scores (AutoCodeBench 24.6–42.2; extra token cost for some models) suggest the borrow checker and lifetimes are a net tax on LLM authors. A Rust-*like* language that compiles to Python/TS can drop ownership and keep the familiar surface.
- Static typing pays off mainly through feedback: decoding constraints, repair loops, and context for holes. Annotations alone did not help in MultiPL-E Python. Design types to be standard, required and informative at API boundaries (the TS `any` result shows agents will escape weak type systems), and expose them to the generation and repair loop.
- Constrained decoding is worthwhile only if the constrainer is complete for the language. A partial type-checker used as a decoder can do real harm (−81%). Ship the full checker as the constrainer, or none.

### Gaps
- No controlled study found comparing LLM correctness on TypeScript vs JavaScript (or typed vs untyped Python) for identical tasks with modern frontier models. MultiPL-E (Codex era) is the closest.
- McEval per-language scores were not retrieved. The Tokenmaxxing paper gives per-language pass rates only in figures. Its non-compile rates per language were not quantified in the text.
- The "When Constraints Backfire" abstract does not name its models or languages.

---

## Q2. Can LLMs learn a new language from a short spec in context? (ICL of DSLs, grammar prompting, Dafny/Verus/Lean as LLM targets, vericoding, Kleppmann, Rattle's skill approach, MoonBit claims)

### Takeaway
Partly. Frontier models pick up unfamiliar languages from documentation plus examples, but accuracy stays well below mainstream languages. Docs combined with worked examples and an execution or checker loop work much better than a grammar dump alone. Among verification languages, Dafny is by far the easiest LLM target (82% union success on vericoding vs 44% Verus and 27% Lean). The paper attributes this to Dafny's uniform mathematical types, against Verus's ghost/exec type split. Rattle (Anthropic, 17 Dec 2026) bets on a roughly 230-line Agent Skill plus checker loop instead of training data.

### Cited Findings

**In-context learning of new languages**
- [E] "Evaluating In-Context Learning of Libraries for Code Generation" (2023): GPT-4 learned new libraries from natural-language descriptions or raw implementations as well as from demonstrations. It showed "non-trivial" ability to learn a new language from scratch, tested on Isabelle with keywords aliased to random strings. — [arXiv 2311.09635](https://arxiv.org/html/2311.09635v2)
- [E] Grammar Prompting (Wang et al., NeurIPS 2023): giving a BNF subset per example, and having the model first predict the grammar it needs, made LLMs competitive on DSL tasks (SMCalFlow, GeoQuery, PDDL, SMILES). **Prepending the full grammar did not yield any improvement** in preliminary experiments. — [arXiv 2305.19234](https://arxiv.org/abs/2305.19234)
- [E] "In-Context Learning for Esoteric Programming Languages" (NeurIPS 2025; Minipy, Pyth, Rhokell, 0815): with documentation and sparse examples, LLMs produce some correct code, but "far below" their mainstream-language performance. Self-scaffolding, which reinserts verified model solutions as examples, raised Pyth on EsoEval from 16.67% to 30.82% and Minipy HumanEval from 51% to 65%. — [NeurIPS 2025](https://neurips.cc/virtual/2025/131647)
- [E] Contradicting signal: EsoLang-Bench (ICLR 2026; Brainfuck, Befunge-98, Whitespace, Unlambda, Shakespeare) found few-shot prompting gave no statistically significant gain over zero-shot. It argues ICL mostly reactivates training priors rather than enabling new learning. — [EsoLang-Bench](https://arxiv.org/html/2603.09678)
- [E] ILA-agent (Jan 2026) gives the model tools to explore official docs and an execution environment for Cangjie, a static-typed, low-resource language. It "significantly outperforms retrieval-augmented baselines" on generation, translation and repair, with "persisting performance gaps". The abstract gives no numbers. — [arXiv 2602.06976](https://arxiv.org/abs/2602.06976)
- [E] Hazel typed-holes study (OOPSLA 2024): with GPT-4 in Hazel, a very low-resource language, no context "did not yield meaningful generations". Type definitions were "absolutely necessary", and type definitions plus relevant headers gave about 3× test performance over types alone. For StarCoder2-15B, type info improved correct solutions by about an order of magnitude. Error-correction rounds helped about 4× with types but no headers, and about 1.5× with both. — [arXiv 2409.00921](https://arxiv.org/html/2409.00921v1)

**Verification-aware languages as LLM targets**
- [E] Vericoding benchmark (Beneficial AI Foundation and MIT; Bursuc, …, Tegmark; 26 Sept 2025) has 12,504 specs (10,868 used): Dafny 2,334, Verus 2,166 and Lean 6,368 after checks. Success rates:
  - Claude Opus 4.1: Dafny 67.5 / Verus 24.6 / Lean 10.7
  - GPT-5: 66.1 / 30.9 / 17.9
  - GPT-5-mini: 66.9 / 16.5 / 5.7
  - Claude Sonnet 4: 64.6 / 19.9 / 11.9
  - Gemini 2.5 Pro: 55.0 / 24.1 / 10.9
  - DeepSeek-chat-v3.1: 36.2 / 6.1 / 0.0
  - Model union: **82.2 / 44.3 / 26.8**

  The authors attribute Verus's gap to its split between ghost types (for specs) and native Rust types (for execution), and to it being newer and lower-resource. Dafny has uniform mathematical types. Lean's gap is attributed to models being trained on theorem proving rather than code verification. Lean Numpy-Triple (Hoare-triple) success was 7.6%. Spec-gaming was blocked by a validator that rejects `assume(false)`, `sorry`, and weakened postconditions such as `ensures true`, and unit tests were withheld. Pure Dafny verification (DafnyBench) improved from 68% (Claude Opus 3, June 2024) to 89% (Opus 4.1), and 96% for the model union. LLMs write implementations easily but struggle with invariants and tactics, and longer solutions correlate with failure. — [arXiv 2509.22908](https://arxiv.org/html/2509.22908v1)
- [E] AlgoVeri (Feb 2026) uses identical contracts across languages: Gemini-3 Flash 40.3% on Dafny, Verus 24.7%. Its numbers are not comparable with vericoding's. — [arXiv 2602.09464](https://arxiv.org/html/2602.09464v1)
- [E] AutoVerus (Microsoft and collaborators, OOPSLA; GPT-4o, multi-agent) produced correct Verus proofs for more than 90% of 150 tasks, more than half within 30 s or 3 LLM calls. Follow-up VeruSAGE: best agent/LLM combination above 80% of 849 systems-verification tasks. — [arXiv 2409.13082](https://arxiv.org/abs/2409.13082v3); [VeruSAGE](https://www.microsoft.com/en-us/research/publication/verusage-a-study-of-agent-based-verification-for-rust-systems/)
- [E] "Dafny as Verification-Aware Intermediate Language" (Li, Zetzsche, Somayyajula; Dafny workshop at POPL 2025; Claude 3.5 Sonnet): the LLM writes Dafny hidden from the user, verifies it, and compiles it to Python. On HumanEval, 144/164 converged and 127/164 (77%) passed, below native Python generation at 86%. A hybrid that falls back to native Python reached about 88%. Limits:
  - Training data: 409 GitHub repos contain Dafny vs over 15M with Python.
  - Output: compiled Python is non-idiomatic and needs a Dafny runtime.
  - Interop: mixed-type Python lists need custom datatypes, which "clearly won't scale".
  - Unchecked steps: equivalence checks were done by an LLM, not symbolically.

  — [arXiv 2501.06283](https://arxiv.org/html/2501.06283v1)
- [E] Ada/SPARK: Marmaragan (Feb 2025; GPT-4o, GNATprove feedback loop) generated correct SPARK annotations for 50.7% of benchmark programs. "The Prover Is the Judge" (2026) used agents writing contracts, invariants and ghost code, with GNATprove discharging 49,280 proof obligations. — [arXiv 2502.07728](https://arxiv.org/abs/2502.07728v1); [arXiv 2607.14340](https://arxiv.org/pdf/2607.14340)
- [E] Liquid Haskell: LHC (ICSE 2025) is a neurosymbolic agent with the LH checker as oracle. A fine-tuned 3B StarCoder reportedly produced refinement types for up to 94% of targets. The snippet was truncated, so verify. — [ICSE 2025](https://conf.researchr.org/details/icse-2025/icse-2025-research-track/115/Neurosymbolic-Modular-Refinement-Type-Inference)

**Opinion: Kleppmann**
- [O] Martin Kleppmann ("Prediction: AI will make formal verification go mainstream," 8 Dec 2025) argues three things. Verification is "about to become vastly cheaper". AI code needs proofs so humans can skip review. Checkers tolerate LLM error because invalid proofs are rejected. He says "the challenge will move to correctly defining the specification" and the limiting factor will be culture. He cites seL4 (8.7k lines of C, about 200k lines of Isabelle, "23 lines of proof and half a person-day for every single line"). The fetched essay names Rocq, Isabelle, Lean, F* and Agda ("Lean is where most of the action is"). Simon Willison's summary lists "Dafny, Nagini, and Verus", but that is Willison's own parenthetical, not a quote. — [Kleppmann](https://martin.kleppmann.com/2025/12/08/ai-formal-verification.html); [Willison](https://simonwillison.net/2025/Dec/9/formal-verification/)
- [O] HN pushback: formal verification doesn't address most day-to-day problems, and real-world specs are hard to write. — [HN thread](https://news.ycombinator.com/item?id=46294574)

**Rattle's skill approach (Anthropic, 17 Dec 2026)**
- [E, primary] The README tells users to give an AI model "the two skills" (`skills/rattle`, `skills/antt`), which follow the Agent Skills format. It gives no AI success numbers. — [Rattle README](https://github.com/anthropics/rattle)
- [E, primary] `skills/rattle/SKILL.md` is about 230 lines and 2,500 words. Description: "Write, prove and speed up Rattle programs (.rt files, with specs/ and proofs/ in AnTT). Use for contracts, loop invariants, open goals, proof errors and fast code under a fixed spec." Structure:
  - A six-step loop: write spec, code and contracts → run `bazel run //PKG:NAME.dev` after each edit → for each open goal, check whether the printed facts make it true. If not, strengthen an invariant or a callee's `ensures`; if so, add a lemma or answer the goal. → Finish only when `bazel build` exits 0 ("`.dev` gives no verdict").
  - A complete worked crate.
  - Tables mapping Rust types and operators to spec forms.
  - A "Rust habits that fail" section.
  - "What to copy" pointers to example repos, and `references/errors.md` for unfamiliar errors.

  Rules include "Never guess a name: copy it", "Open goals are normal", "Never get a pass by weakening a contract, strengthening a `requires`", bans on `proved = False`, `unproved` and `axioms` unless asked, and "If a claim can't be proved, say which goal is open and why". It also has a mutation sanity check: break the body on purpose to confirm a too-weak contract is caught. — [SKILL.md](https://raw.githubusercontent.com/anthropics/rattle/main/skills/rattle/SKILL.md)

**MoonBit's "AI-friendly" claims**
- [O/vendor] MoonBit's blog (18 Apr 2024) and LLM4Code 2024 paper describe:
  - a "semantic sampler" that uses parser and static-analyser feedback during decoding, so tokens are syntactically valid and free of obvious type errors;
  - claimed costs of about 3% performance loss and about 0.86 s added delay per enhancement;
  - static types to reduce hallucinated methods;
  - an integrated toolchain and WASM sandboxing.

  The blog gives no baseline or dataset. A separate claim of "thousands of lines… running perfectly the first time" is unverified. — [MoonBit blog](https://www.moonbitlang.com/blog/ai-coding); [LLM4Code 2024](https://conf.researchr.org/details/icse-2024/llm4code-2024-papers/9/MoonBit-Explore-the-Design-of-an-AI-Friendly-Programming-Language)

### Inferences
- A short spec alone is insufficient. The evidence favours (1) a compact, example-heavy skill document (Rattle's 230 lines, with tables mapping familiar Rust and TS idioms to the new language's forms), (2) a tight checker loop, (3) typed context for holes, and (4) self-scaffolding with verified examples. A full BNF dump is not enough.
- Vericoding's Dafny > Verus result is the clearest language-design signal for a contract-first language. **Specs and code should share one type universe**, with no ghost/exec type split, and contracts should use ordinary expression syntax. That favours the "requires/ensures over plain types + SMT" design.
- The Dafny→Python result (77% vs 86% native) warns that verification-via-intermediate-language can *lower* end-to-end pass rates. The causes are interop friction with dynamic host types and non-idiomatic output. A language compiling to Python/TS needs first-class typed FFI for host values and idiomatic, runtime-free output. It also needs a fallback path.
- Anti-gaming is essential and can be built into the tool. Vericoding's validator (reject `assume(false)`, `sorry`, weakened ensures) and Rattle's skill rules map directly onto compiler-enforced checks. Examples: diff contracts against a locked spec; flag `ensures true`; run mutation tests to detect vacuous contracts.

### Gaps
- No public data yet on LLM success rates writing Rattle. The repo is 2 days old, and the README states no numbers.
- The `skills/antt` file and `references/errors.md` were not read.
- No numbers for the in-context documentation experiments in the no-resource paper, or for ILA-agent; both appear only in the full texts.
- No independent evaluation of MoonBit's semantic sampler was found.

---

## Q3. Existing AI-native or LLM-oriented language projects: what got traction, what failed?

### Takeaway
As of Dec 2026, no "AI-native" general-purpose language has evidence that agents write it more correctly than mainstream languages. Projects with traction include Rattle (20.6k stars in 2 days, but x86-64 Linux only and an explicitly unmaintained research preview), Vercel's Zero (about 5.8k stars, JSON diagnostics and capabilities, no measured agent gains) and MoonBit (vendor claims only). Verification languages (Dafny, Verus, Lean) have the strongest empirical LLM results. Agent-orchestration "languages" (Pel, Weft, LMQL, PDL) solve a different problem.

### Cited Findings

**Anthropic Rattle (17 Dec 2026)**
- [E/primary] "Rust-like, dependently-typed language" with Rust syntax, type system, MIR and stdlib. Contracts (`requires`/`ensures`) and proofs are written in AnTT, a Cartesian cubical type theory proof assistant. Contracts become proof obligations over MIR. Verification runs "all the way down to their executable's bytes" via verified backends targeting **x86-64 Linux only (no glibc)**. The frontend lowering from source to MIR is trusted.
  - Goals: "10x faster debug builds than Rust" and "<100ms from an edit to a binary in incremental mode" (aims, not measured).
  - Demos: a verified zlib about 1.5× libdeflate's decompression speed; most of Mathlib (over 230k theorems) translated into AnTT.
  - Status: "Research preview. Not maintained and not accepting contributions"; "known holes"; not security audited. Apache-2.0.
  - Stated motivation: verification is "critical… when LLMs write most code."
  - Listed open questions include effects, contract legibility and incremental adoption. — [Rattle README](https://github.com/anthropics/rattle)
- [E] GitHub API: 20,570 stars; repo created 2026-12-17. — [anthropics/rattle](https://github.com/anthropics/rattle)
- Secondary coverage (some outlets look AI-generated or thinly sourced): [Analytics India Mag](https://analyticsindiamag.com/ai-news/anthropic-launches-rattle-a-new-programming-language-to-verify-ai-generated-code); [HackerNoon](https://hackernoon.com/rattle-vs-rust-anthropics-new-programming-language-proves-code-correct-down-to-the-x86-bytes)

**Vercel Labs Zero (15 May 2026)**
- [E/primary-ish] Experimental systems language "faster, smaller, and easier for agents to use and repair":
  - Every subcommand takes `--json` and shares one diagnostic schema, with stable error codes (e.g. `NAM003`) and typed repair metadata (e.g. "declare-missing-symbol").
  - `zero fix --plan --json` returns a machine-readable repair plan the agent can accept, edit or reject.
  - Effects use capabilities: any function touching the outside world must take a `World` capability.
  - v0.3.0 made a binary `zero.graph` store the compiler input, with `.0` text files as projections. Agents use `zero query`/`zero patch`, and edits are guarded by graph hashes so stale patches fail.
  - v0.3.4 by Aug 2026; native binaries (hello world 16.2 KiB).
  - **"no measured results showing agents performing better with Zero."**
  - HN reception was mixed: "structured error messages have existed for decades"; agents will do best in languages common in pretraining. — [InfoQ, Aug 2026](https://infoq.com/news/2026/08/vercel-ships-zero-ai); [MarkTechPost](https://www.marktechpost.com/2026/05/17/vercel-labs-introduces-zero-a-systems-programming-language-designed-so-ai-agents-can-read-repair-and-ship-native-programs/)
- [E] GitHub API: the repo is now `vercel-labs/zerolang` (redirect from `vercel-labs/zero`), 5,821 stars, created 2026-05-15. — [vercel-labs/zerolang](https://github.com/vercel-labs/zerolang)

**MoonBit**
- [O/vendor] Positioned as an "AI-friendly" language since its LLM4Code 2024 paper; see Q2. GitHub API: `moonbitlang/moonbit-docs` has 2,604 stars and `moonbitlang/core` 1,287. A 2026 TSE-accepted study treats MoonBit-class languages as "no-resource" for LLMs. — [MoonBit blog](https://www.moonbitlang.com/blog/ai-coding); [arXiv 2606.16827](https://arxiv.org/abs/2606.16827); [moonbitlang/core](https://github.com/moonbitlang/core)

**Small 2026 "language for agents" launches (little or no evidence)**
- [O] Magpie (announced 27 Feb 2026 by Daniel Hong as "the world's first programming language designed for LLMs and AI Agents"). It makes source match the compiler IR, compiles via LLVM, and ships an MCP server, context packing and structured diagnostics. A v0.1 Rust workspace with very little community activity. Its "3.5× faster compilation feedback per token" is the creator's own claim. — [X post](https://x.com/unifiedh/status/2027414686116024468); [Ted Neward review](https://research.tedneward.com/languages/magpie2)
- [O] Weft (Apr 2026): LLM calls, human-in-the-loop waits and durable execution as primitives. Even its write-up says library approaches are probably the pragmatic choice for now. — [Weft article](https://lucaberton.com/blog/weft-programming-language-ai-agents-durable-execution/)
- [E/academic] Pel (May 2025), a language for orchestrating agents — [arXiv 2505.13453](https://arxiv.org/pdf/2505.13453). Quasar (June 2025), a language specialized for LLM code actions — [arXiv 2506.12202](https://arxiv.org/abs/2506.12202). "Agent-Native by Design" (Nov 2026) — [arXiv 2611.21298](https://arxiv.org/pdf/2611.21298).
- [E] LACUNA (Odersky group, EPFL, May 2026): each agent step is a typed hole `agent[T](task)`. The model fills it with code that the compiler checks against the surrounding program before execution, and rejected actions leave state unchanged. On BrowseComp-Plus, 8.6% of generations were rejected pre-execution, with 0.7 retries per query and 27.1% accuracy. τ²-bench: 76.0% of 392 tasks, about on par with baseline. — [arXiv 2605.28617](https://arxiv.org/abs/2605.28617)
- [E] LMQL (ETH): 4,231 stars, last push May 2025, i.e. stagnant. DSPy: 39,585 stars, active. These are LLM *programming* frameworks, not languages LLMs author. — [eth-sri/lmql](https://github.com/eth-sri/lmql); [stanfordnlp/dspy](https://github.com/stanfordnlp/dspy)

**Verification and effect languages: traction (GitHub API stars, 19 Dec 2026)**
- Lean 4: 11,082 — [leanprover/lean4](https://github.com/leanprover/lean4)
- Verus: 4,384 — [verus-lang/verus](https://github.com/verus-lang/verus)
- Dafny: 3,750 — [dafny-lang/dafny](https://github.com/dafny-lang/dafny)
- Koka: 4,168 — [koka-lang/koka](https://github.com/koka-lang/koka)
- Liquid Haskell: 1,349 — [ucsd-progsys/liquidhaskell](https://github.com/ucsd-progsys/liquidhaskell)
- Hazel: 1,203 — [hazelgrove/hazel](https://github.com/hazelgrove/hazel)
- SPARK 2014 repo: 336 — [AdaCore/spark2014](https://github.com/AdaCore/spark2014)
- Whiley compiler: 229, **last push Feb 2023 (dormant)** — [Whiley/WhileyCompiler](https://github.com/Whiley/WhileyCompiler)
- Non-AI general-purpose comparators: Gleam 22,138 ([gleam-lang/gleam](https://github.com/gleam-lang/gleam)); Roc 6,370 ([roc-lang/roc](https://github.com/roc-lang/roc)); Unison 6,840 ([unisonweb/unison](https://github.com/unisonweb/unison)); Mojo/Modular monorepo 30,304 ([modular/modular](https://github.com/modular/modular)).
- [E] Unison 1.0 shipped 25 Nov 2025. Functions are identified by a hash of their implementation and code is stored as ASTs in a database. Claims: "perfect incremental compilation", instant non-breaking renames, and semantically aware version control. 1,300+ project authors. The README links an "AI Agent Server (MCP)" guide; no agent evaluation was found. — [Unison 1.0](https://unison-lang.org/unison-1-0); [README](https://raw.githubusercontent.com/unisonweb/unison/trunk/README.md)

### Inferences
- The traction pattern: languages succeed with agents when (a) they piggyback on a mainstream syntax and ecosystem (Rattle on Rust, Dafny compiling to mainstream targets), or (b) a checker gives a hard pass/fail signal (Dafny, Verus, Lean, SPARK). Novel syntax plus vendor AI-friendliness claims (MoonBit, Magpie) have not produced published evidence.
- Rattle validates the proposed design direction: Rust-like syntax, `requires`/`ensures`, and an agent skill plus checker loop. It leaves the proposed language's niche open, because it targets native x86-64 Linux with dependent-type proofs (AnTT) rather than Python/TS with SMT. It is unmaintained, and effects, contract legibility and incremental adoption are its own listed open questions. That matches the user's earlier memory note that Rattle is not usable on arm64 Mac.
- Zero's graph store with hash-guarded patches, and Unison's content addressing, point to stale-edit protection as an agent-relevant feature, separate from syntax. Neither has measured benefit yet.

### Gaps
- No language named "Kaya" or "Magic" for AI agents was found (Magic.dev is a model company). Nothing reliable was found on these names.
- No AI-specific evidence was found for Roc, Gleam or Koka. Eiffel/AutoProof plus LLM work was not found in this pass. Whiley appears dormant.
- Rattle's HN discussion and early community reports were not retrieved; the repo is 2 days old.

---

## Q4. Design properties argued to help AI authors (explicitness, local reasoning, canonical form, no implicit coercions, effects, structured diagnostics, holes, token efficiency)

### Takeaway
Most "AI-friendly language" properties are opinion from practitioners and vendors (Ronacher, Zero, MoonBit, Magpie). The few with measurements:
- typed context and holes help a lot (Hazel);
- detailed type errors beat terse ones (Krishnamurthi and Flatt);
- type info beats test-only feedback;
- AI-oriented grammar can cut about 10–14% of tokens without accuracy loss (SimPy);
- first-pass correctness and retries outweigh raw syntax token counts in total cost.

### Cited Findings

**Opinion: Armin Ronacher, "A language for agents" (9 Feb 2026)**

[O] He proposes:
- braces over significant whitespace, while noting that runs of closing parens tokenize badly;
- explicit effects, e.g. `needs { time, rng }`, which tests can inject;
- results over exceptions ("Agents struggle with exceptions, they are afraid of them");
- diff-stable syntax with few multi-line constructs;
- greppability, e.g. Go's package-prefixed names;
- local reasoning ("agents really like local reasoning");
- dependency-aware builds and no import cycles;
- no macros (generics and comptime are fine);
- one-to-one declaration↔import mapping, with no barrels, re-exports or aliases;
- explicit types rather than heavy inference;
- one command that lints, compiles and passes/fails ("Ideally it either runs or doesn't"; he criticises TypeScript for running code that fails type checks);
- deterministic, mock-friendly tests.

He also notes agents do better in well-represented languages: TypeScript over Python for him, and Zig suffers from being underrepresented and fast-changing. — [Ronacher](https://lucumr.pocoo.org/2026/2/9/a-language-for-agents.md)

**Vendor claims (no published measurements)**
- [O/vendor] Zero: JSON diagnostics, stable codes, repair plans, capabilities for effects, graph-hash-guarded edits. — [InfoQ](https://infoq.com/news/2026/08/vercel-ships-zero-ai)
- [O/vendor] MoonBit: static types, semantic-sampler decoding, integrated toolchain. Search coverage also attributes a "flat/no-nesting syntax, KV-cache-friendly" argument to MoonBit, but the April 2024 post fetched does not contain it. — [MoonBit blog](https://www.moonbitlang.com/blog/ai-coding); [MoonBit (search summary)](https://www.moonbitlang.com/blog/moonbit-ai)
- [O/vendor] Magpie: remove ambiguity so the first attempt is correct; source mirrors the IR; MCP server; token-budget-aware module summaries. — [Ted Neward review](https://research.tedneward.com/languages/magpie2)

**Holes and typed placeholders**
- [E] Hazel/ChatLSP (OOPSLA 2024): supplying the expected type and typing context of the hole, which the language server gives even in erroneous programs, was the single most impactful context. Static retrieval beat vector retrieval. The authors propose ChatLSP, an LSP extension exposing hole types and context to AI. — [arXiv 2409.00921](https://arxiv.org/html/2409.00921v1)
- [E] LACUNA: typed holes as the unit of agent action. The compiler checks each filled hole before it runs, giving atomic accept/reject plus diagnostic-driven retry. — [arXiv 2605.28617](https://arxiv.org/abs/2605.28617)
- [E/primary] Rattle's skill treats "open goals" as normal, printing the goal and the facts available, and asks the agent to report which goal stays open and why rather than fake a pass. — [SKILL.md](https://raw.githubusercontent.com/anthropics/rattle/main/skills/rattle/SKILL.md)

**Token efficiency**
- [E] SimPy, "AI Coders Are Among Us" (ISSTA 2024): an AI-oriented Python grammar with the same AST and human formatting removed. It cut tokens by 13.5% (CodeLlama) and 10.4% (GPT-4) while keeping or improving task performance. It converts losslessly to and from Python. — [arXiv 2404.16333](https://arxiv.org/abs/2404.16333)
- [E, informal] Martin Alderson (Jan 2026), RosettaCode across 19 languages: a 2.6× token gap between C (worst) and Clojure (best). Dynamic and type-inferred functional languages (Haskell, F#) were most efficient. Secondary reports disagree on which tokenizer he used (GPT-4 vs Llama 3). A forum reply reports J at about 70 tokens vs Clojure 109, and APL penalised by glyph tokenization. — [Alderson](https://martinalderson.com/posts/which-programming-languages-are-most-token-efficient/); [Julia Discourse](https://discourse.julialang.org/t/julia-is-one-of-the-most-token-efficient-programming-languages/134996)
- [E, anecdotal] A practitioner test found first-pass correctness, not language, drove token use: Go burned 5.4× more tokens in that run. — [Towards AI](https://pub.towardsai.net/go-vs-python-vs-typescript-which-is-the-most-efficient-in-llm-assisted-programming-821b273eb65a)
- [E] Total agent cost is dominated by familiarity and iteration (Python cheapest, OCaml 1.28–1.69×), not by source-code token count. — [arXiv 2607.22807v2](https://arxiv.org/html/2607.22807v2)

**Explicit types, effects and escape hatches**
- [E] Agents use TypeScript `any` about 9× more than humans, so escape hatches get exploited. — [arXiv 2602.17955](https://arxiv.org/html/2602.17955)
- [E] Untyped (test-only) feedback cost agents more tokens and lowered fix rates. qwen2.5-coder:14b used about 11.4k input tokens and 209 s untyped vs about 7.1–7.4k tokens and 133–143 s typed. — [arXiv 2606.01522](https://arxiv.org/html/2606.01522v1)

### Inferences
- Properties with direct evidence:
  - make hole types and typing context queryable (ChatLSP-style);
  - give detailed, located type errors;
  - make the type system mandatory at boundaries with no silent `any`/`Dynamic` escape;
  - provide one pass/fail command.
- Properties that are coherent opinion but unmeasured: explicit effects, results over exceptions, no macros, one-to-one imports, greppable qualified names, diff-stable syntax, a canonical formatter. They are cheap to adopt and consistent with the local-reasoning evidence. Treat them as hypotheses to A/B test with agents.
- Tension: explicit types and contracts add tokens (Alderson: type declarations cost tokens), but evidence suggests correctness and fewer iterations dominate total cost. The design can keep explicit signatures and contracts at function boundaries, allow inference inside bodies, and use a SimPy-style compact canonical form only if measured.

### Gaps
- No controlled experiment found isolating effect declarations, exceptions vs results, macros, or import style on LLM correctness.
- No measurement found of whitespace vs braces for LLM edit accuracy beyond anecdote.
- MoonBit's flat-syntax/KV-cache claim could not be confirmed in a primary source.

---

## Q5. Evidence that structured / machine-readable compiler feedback improves LLM repair loops

### Takeaway
There is solid evidence that *more informative* compiler feedback improves LLM repair. Detail helps, type errors beat test failures, and the compiler-in-the-loop works (RustAssistant about 74%, SPARK 50.7%, AutoVerus above 90%). Returns diminish after 2–3 iterations. No study was found that isolates *JSON vs plain-text formatting* of the same diagnostic. Machine-readable formats (Zero) are justified by engineering argument, not by measured gains.

### Cited Findings
- [E] Krishnamurthi and Flatt, "Type-Error Ablation and AI Coding Agents" (arXiv 1 June 2026). Setup: Shplait (a typed Racket-family language) with four error modes. *untyped* (checker off, tests only); *min* (two conflicting types); *proximate* (plus the conflict expression); *all* (full unification stack with locations). Fix rates (untyped / min / proximate / all):
  - qwen2.5-coder:14b via aider, 2,400 trials: 33.5 / 41.7 / 47.8 / 52.8. Trend test z=5.44, p≈2.6×10⁻⁸.
  - claude-haiku-4.5: 92.8 / 93.3 / 94.2 / 95.7.
  - claude-haiku-4.5 with identifiers obfuscated: 62.8 / 54.0 / 65.8 / 69.7, non-monotonic.

  97.9% of fixes that type-checked also passed semantic tests. The authors recommend two reporting modes, a terse human mode and a detailed AI mode, and call LM-targeted error design "an open and important problem". They stress it is preliminary: one language, small programs, single-error chaffs. — [arXiv 2606.01522](https://arxiv.org/html/2606.01522v1)
- [E] FeedbackEval (2025): repair success by feedback type was mixed feedback 63.6%, minimal 53.1%, compiler feedback 49.2%. Iterative feedback helps, with diminishing returns after 2–3 iterations. — [arXiv 2504.06939](https://arxiv.org/html/2504.06939v2)
- [E] Iterative self-repair study (2026): self-repair raised pass rates by +4.9 to +17.1 pp (HumanEval) and +16.0 to +30.0 pp (MBPP). Name errors were repaired about 77% of the time, assertion errors only about 45%. Precise static errors are easier to repair than behavioural failures. — [arXiv 2604.10508](https://arxiv.org/html/2604.10508v1)
- [E] Mathematical-programming compiler-in-the-loop ablation (2026) compared three diagnostic levels: none (generic syntax error), partial (plus line), and full (plus description and fix hint). In the hard ablation, accuracy collapsed to 10.0%, with failures dominated by compile errors. — [arXiv 2601.17670](https://arxiv.org/pdf/2601.17670)
- [E] Type-constrained sampling during *repair* resolved 53.7% more compile errors than vanilla decoding with the error message. Gemma 2 2B repaired 33.5%→56.4% of non-compiling HumanEval programs. — [arXiv 2504.09246](https://arxiv.org/abs/2504.09246)
- [E] RustAssistant: an LLM↔rustc iteration loop with careful prompting reached about 74% on real-world compile errors (GPT-4). — [arXiv 2308.05177](https://arxiv.org/abs/2308.05177)
- [E] Industrial embedded C/C++: LLM repair reached a 63% CI pass rate on previously failing builds, with 83% of successful fixes confirmed accurate by developers. Context for compile errors is scarce. — [arXiv 2510.13575](https://arxiv.org/html/2510.13575v1)
- [E] Hazel: error-correction rounds helped about 4× when types but no headers were given, and about 1.5× with both. They helped less in TypeScript (about 1.2×) because GPT-4 rarely made the syntax errors there. — [arXiv 2409.00921](https://arxiv.org/html/2409.00921v1)
- [E] SPARK (Marmaragan): feeding GNATprove "medium" messages back on retry, plus pre-compiled error explanations, contributed to 50.7% correct annotations (GPT-4o). — [arXiv 2502.07728](https://arxiv.org/abs/2502.07728v1)
- [E, human-subject contrast] For humans, GPT-4-rewritten error messages beat conventional compiler messages in only 1 of 6 tasks (106 students), and verbose rewrites can hurt. Readability for humans is not the same as repairability. — [arXiv 2409.18661](https://arxiv.org/abs/2409.18661)
- [O/vendor] Zero's design for machine-readable diagnostics: `--json` everywhere, one schema, stable codes, typed repair metadata, and `fix --plan --json` that the agent can accept or reject. No measured gains reported. — [InfoQ](https://infoq.com/news/2026/08/vercel-ships-zero-ai)
- [E/primary] Rattle's skill shows the text-based alternative: filter output with `grep -E '^error|^    goal'`, read concrete counterexample values from `grind_qf`/`omega` ("real values point to a bug or a weak invariant"), and consult `references/errors.md`. — [SKILL.md](https://raw.githubusercontent.com/anthropics/rattle/main/skills/rattle/SKILL.md)

### Inferences
- For the proposed language, the evidence supports diagnostics that are detailed for agents and carry:
  - full located type-inference chains;
  - expected vs actual types;
  - the hole or goal type plus in-scope facts;
  - **concrete SMT counterexample values** for failed `requires`/`ensures` (Rattle relies on these);
  - a fix hint.

  Two output modes (human and agent), as Krishnamurthi and Flatt recommend.
- JSON with stable codes is still worth shipping. It makes filtering, deduplication, telemetry and repair plans reliable for tools. But claim it as an engineering convenience, not a proven accuracy gain, unless the project runs its own JSON-vs-text A/B test (an open research contribution).
- Budget for 2–3 repair iterations per failure. Beyond that, returns diminish (FeedbackEval), and agents start revising already-passing code (Wu et al.). An explicit "verified, stop" signal, like Rattle's "finish when `bazel build` exits 0", helps.

### Gaps
- No controlled study found comparing JSON/SARIF/LSP-structured diagnostics with plain-text diagnostics of identical content for LLM repair.
- No study found on SMT counterexample presentation formats for LLM repair of contract failures. Vericoding and AutoVerus use verifier output but do not ablate its format.
- Krishnamurthi and Flatt cover one small language and single-error programs. Generalisation to multi-error, large codebases is untested.
