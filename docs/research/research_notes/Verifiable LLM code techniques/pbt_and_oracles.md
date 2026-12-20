# LLM-written property-based tests, test oracles and differential testing for verifying AI-generated code (through Dec 2026)

Scope note: numbers below come from arXiv abstract or HTML pages, conference pages and official docs fetched on 2026-12-19. Where a figure came only from a search-engine snippet and not from the paper page itself, it is marked "(snippet-level)". Several 2026 papers are preprints with no venue listed.

## 1. Can LLMs write good properties and oracles? (Vikram et al. / PBT-GPT, PGS, Agentic PBT, Hypothesis ghostwriter, TOGA/TOGLL, metamorphic relations, 2026 follow-ups)

### Takeaway
LLMs can write useful properties and oracles, but only after heavy filtering. Raw validity and soundness are low (GPT-4: 25.5% valid and sound with single-stage prompting, 41.7% with two-stage). Coverage of documented properties is poor (about 21% at best in 2023–24 models). Agentic pipelines find real bugs at about $10 per valid bug, yet roughly half of their reports are false or unwanted. Neural "assertion oracle" generators such as TOGA turned out much weaker than first claimed when evaluated realistically. TOGLL (ICSE 2025) improved on them substantially.

### Cited Findings
**Vikram, Lemieux, Sunshine, Padhye, "Can Large Language Models Write Good Property-Based Tests?" (arXiv 2307.04346; v1 10 Jul 2023, v2 22 Jul 2024)**
- Setup: generate Hypothesis PBTs from API documentation for 40 Python library API methods. Models: GPT-4, Gemini-1.5-Pro, Claude-3-Opus. Metrics: validity (runs without spurious errors), soundness (assertions hold for correct implementations) and a new "property coverage" metric based on "property mutants" — [arXiv abs](https://arxiv.org/abs/2307.04346)
- Valid / valid-and-sound rates (Table 2, v2) — [arXiv HTML v2](https://arxiv.org/html/2307.04346v2):
  - Claude-3-Opus: single-stage 24.7% valid / 7.4% valid and sound (n=215); two-stage 45.4% / 31.0% (n=931)
  - Gemini-1.5-Pro: single-stage 17.7% / 11.4% (n=220); two-stage 26.2% / 15.5% (n=799)
  - GPT-4: single-stage 45.8% / 25.5% (n=212); two-stage 54.6% / 41.7% (n=733)
- Two-stage prompting (list the properties first, then write one property per test) beat single-stage for every model. Best config (GPT-4 two-stage) needed 2.4 samples on average to get one valid and sound PBT. Among valid tests, GPT-4 two-stage averaged 87% soundness — [arXiv HTML v2](https://arxiv.org/html/2307.04346v2)
- Property coverage over 200 documented properties: Claude 9% / 13%, Gemini 5.5% / 12%, GPT-4 7% / 20.5% (single / two-stage). The abstract rounds the best to "21% of properties extractable from API documentation" — [arXiv HTML v2](https://arxiv.org/html/2307.04346v2); [arXiv abs](https://arxiv.org/abs/2307.04346)
- Property-mutant kill scores (Table 4): Claude 58.0% / 59.7%, Gemini 43.6% / 62.7%, GPT-4 79.8% (89 mutants) / 51.9% (480 mutants) — [arXiv HTML v2](https://arxiv.org/html/2307.04346v2)
- Their automatic soundness check agreed with human judgment at 100% precision and 97% recall — [arXiv abs](https://arxiv.org/abs/2307.04346)
- Failure modes:
  - Invalid tests came from hallucinated generators that crash on some random inputs (e.g., a `timedelta` strategy raising `OverflowError` for large `days`).
  - Unsound tests came from hallucinated properties absent from the docs (e.g., assuming undirected graphs for `networkx.find_cycle`) and missed edge cases (ISO week boundaries in `date.isocalendar`).
  - Results were better for `datetime`/`zlib` than for `networkx`/`pandas`.

  — [arXiv HTML v2](https://arxiv.org/html/2307.04346v2)

**Property-Generated Solver (PGS), He, Chen, Zhang, Gao, Sheng (arXiv 2506.18315)**
- v1 (23 Jun 2025), titled "Use Property-Based Testing to Bridge LLM Code Generation and Validation": two agents, a Generator and a Tester. Claims 23.1%–37.3% relative pass@1 gains over established TDD methods. No models or benchmarks are named in the abstract — [arXiv v1](https://arxiv.org/abs/2506.18315v1)
- v2 (revised 1 May 2026), retitled "Effective LLM Code Refinement via Property-Oriented and Structurally Minimal Feedback". Claims are narrowed to:
  - "up to 13.4%" pass@1 improvement over other TDD-based methods
  - a fix rate above 64% on problems the model initially failed
  - a bug-fix rate 1.4x–1.6x higher than the strongest debugging-based approaches

  The core idea: check high-level properties (e.g., "a sort's output is non-decreasing") and feed the LLM the simplest failing counterexample. The paper argues feedback quality matters more than test quantity — [arXiv abs v2](https://arxiv.org/abs/2506.18315)
- Note: the headline gain shrank between versions (relative 23–37% in v1 vs "up to 13.4%" in v2). Cite the version you use.

**Agentic Property-Based Testing, Maaz, DeVoe, Hatfield-Dodds, Carlini (arXiv 2510.09907; 10 Oct 2025; NeurIPS 2025 DL4Code workshop)**
- The agent is a Markdown prompt running on Claude Code with Claude Opus 4.1. It reads a module, infers function-level and cross-function properties, writes and runs Hypothesis tests, triages failures and writes bug reports — [arXiv HTML](https://arxiv.org/html/2510.09907v1); [arXiv abs](https://arxiv.org/abs/2510.09907)
- Scale and cost — [arXiv HTML](https://arxiv.org/html/2510.09907v1):
  - 100 packages, 933 modules, up to 20 agents at once
  - 984 bug reports in 786 modules (84.2%)
  - 136.6 hours total (8.8 min/module, about 110 turns per run)
  - 2.21B tokens
  - $5,474.20 total: $5.56 per report, about $9.93 per valid bug
- Precision — [arXiv HTML](https://arxiv.org/html/2510.09907v1); [arXiv abs](https://arxiv.org/abs/2510.09907):
  - Manual review: 56% of reports were valid bugs; 32% were valid and worth reporting. Inter-rater κ = 0.31.
  - Estimated false discovery rate: 95% CI [30.2%, 57.8%].
  - With a ranking rubric, the top 21 reports were 86% valid and 81% worth reporting (18 and 17 of 21).
  - 5 bugs reported to maintainers, 4 with patches, 3 merged.
- Example bugs:
  - `numpy.random.wald` returned negative samples for large means (catastrophic cancellation; patch merged)
  - `aws-lambda-powertools` `slice_dictionary` repeated the first chunk (patch merged)
  - `cloudformation-cli` `item_hash` hashed all lists identically because `.sort()` returns `None`
  - `tokenizers` emitted malformed HSL strings (patch merged)

  Main false-positive cause: intent ambiguity. Example: the `requests` LookupDict "bug" tested dict behaviour the maintainer never intended, and the `dateutil` Julian-calendar easter behaviour was intended — [arXiv HTML](https://arxiv.org/html/2510.09907v1)

**Multi-domain follow-up: Naziri, Qin, Patel, d'Amorim, "A Multi-Domain Study on the Effectiveness of LLMs at Writing Property-Based Tests" (arXiv 2610.34487; v1 25 Oct 2026, v2 5 Nov 2026)**
- Compared Proptest-AI and Agentic-PBT using Opus 5 and GLM-5.3-Flash on 10 programs in 5 domains: DL libraries (PyTorch), databases (PostgreSQL), system software, compilers and LLM serving engines — [arXiv abs](https://arxiv.org/abs/2610.34487)
- Agentic-PBT covered more branches than Proptest-AI on 7/10 programs with Opus 5 and 10/10 with GLM-5.3-Flash — [arXiv abs](https://arxiv.org/abs/2610.34487)
- Domain-specific fuzzers covered more than Agentic-PBT on compilers and PostgreSQL, but less on PyTorch — [arXiv abs](https://arxiv.org/abs/2610.34487)
- 180 bug reports filed. 44 duplicated reports others filed after the models' knowledge cutoffs. Maintainers confirmed 65 of the rest and fixed 23 — [arXiv abs](https://arxiv.org/abs/2610.34487)

**Other 2026 PBT tooling**
- Ephyra (Alperen Keles, arXiv 2611.23282, submitted 23 Oct 2026): a Rust PBT library built around "customizability, observability and generator synthesis". Applied to 14 open-source systems, it found 349 bugs and 300 were reported. No LLM is named on the abstract page. The arXiv ID (2611) does not match the October submission date — [arXiv abs](https://arxiv.org/abs/2611.23282)
- Propilot ("Tensor Algebraic Property Skeletons", arXiv 2606.06747, June 2026): an agentic PBT framework for DL compilers, evaluated on TVM. Its authors say the design cuts repeated or invalid LLM-generated PBTs (snippet-level) — [arXiv HTML](https://arxiv.org/html/2606.06747)

**Hypothesis ghostwriter (non-LLM baseline)**
- `hypothesis.extra.ghostwriter` infers strategies from function names, argument names, type annotations, defaults and docstrings. When it can't infer one, it emits `st.nothing()` with a `# TODO` — [Hypothesis docs](https://hypothesis.readthedocs.io/en/latest/reference/integrations.html)
- Templates — [Hypothesis docs](https://hypothesis.readthedocs.io/en/latest/reference/integrations.html):
  - `fuzz()`: valid inputs raise only expected exceptions
  - `idempotent()`: f(f(x)) == f(x)
  - `roundtrip()`: e.g., `json.loads(json.dumps(x)) == x`
  - `equivalent()`: same outputs across implementations; the docs pitch it as an oracle or differential test, with `allow_same_errors`
  - `binary_operation()`: associativity, commutativity, identity, distributivity
  - `ufunc()`: NumPy broadcasting and dtype casting
  - `magic()`: picks among these, falling back to `fuzz()`
- The docs say the output is a "starting point for human authorship" and that `ufunc()` output probably needs extra assertions — [Hypothesis docs](https://hypothesis.readthedocs.io/en/latest/reference/integrations.html)

**Neural / LLM assertion-oracle generation (TOGA, TOGLL)**
- TOGA's original evaluation reported a 25% false positive rate. Liu et al. (ISSTA 2023) argue that setup was unrealistic: test prefixes were generated from bug-fixed versions, the metric was poor and there was no simple baseline. Under their realistic TEval+ setup — [arXiv 2305.17047](https://arxiv.org/abs/2305.17047v1); [ISSTA 2023 page](https://2023.issta.org/details/issta-2023-technical-papers/40/Towards-More-Realistic-Evaluation-for-Neural-Test-Oracle-Generation) (snippet-level):
  - TOGA's precision was 0.38%
  - a trivial "NoException" baseline found 61% of the bugs TOGA found, at twice the precision
- Hossain et al. (arXiv 2307.16023) did a large-scale evaluation. Over 47% of TOGA's assertion oracles were false positives, and true-positive assertions raised fault detection by only 0.3% — [arXiv 2307.16023](https://arxiv.org/pdf/2307.16023) (snippet-level)
- TOGLL (Hossain and Dwyer, ICSE 2025, pp. 1475–1487; arXiv 2405.03786) — [arXiv abs](https://arxiv.org/abs/2405.03786):
  - picked the best of 7 fine-tuned code LLMs x 6 prompts, trained on SF110
  - evaluated on 25 Java projects
  - produced 3.8x more correct assertion oracles and 4.9x more exception oracles than the baselines (EvoSuite, TOGA)
  - detected 1,023 unique bugs EvoSuite missed, which the authors say is about 10x what TOGA detects

**LLM-generated metamorphic relations (MRs)**
- Shin et al. (arXiv 2401.17019) prompted GPT-3.5 and GPT-4 with requirement documents to derive executable MRs and reported them comprehensible and relevant. A 2025 study (arXiv 2503.22141) found GPT-4 better than GPT-3.5 at producing accurate, useful MRs across 9 systems under test. An earlier GPT-4 experience report (arXiv 2310.19204) also covered 9 systems. None gave headline accuracy figures in the snippets I saw — [arXiv 2401.17019](https://www.arxiv.org/pdf/2401.17019); [arXiv 2503.22141](https://arxiv.org/abs/2503.22141); [arXiv 2310.19204](https://arxiv.org/html/2310.19204v2) (snippet-level)

**Industry adoption**
- AWS Kiro turns EARS-format requirements into properties and generates PBTs with Hypothesis (Python) and fast-check (TypeScript), describing them as an "executable specification" — [Kiro blog](https://kiro.dev/blog/property-based-testing/); [Kiro docs](https://kiro.dev/docs/specs/correctness/)
- Kiro's docs warn that not every requirement maps cleanly to a property. Requirements that depend on external services or non-deterministic behaviour may need mocks or example-based tests — [Kiro docs](https://kiro.dev/docs/specs/correctness/) (via search summary)

### Inferences
- Validity is the cheap filter: run the test and discard crashes or flaky generators. Soundness is the expensive one, because it needs a known-correct reference or a human. In Vikram's data, roughly 1 in 4 to 1 in 2 *valid* tests was still unsound for weaker configs.
- "Property coverage" of about 20% means that when LLM-written PBTs pass, they leave most of the spec unchecked. Treat a passing LLM PBT suite as evidence, not proof.
- Generator synthesis is a bottleneck: crashing strategies in Vikram, Ephyra's focus on generator synthesis, and fuzzers beating agents on compilers and PostgreSQL all point the same way. Structured-input domains need hand-built or grammar-based generators.
- The TOGA story warns against judging oracle generators with tests derived from the fixed program. Any oracle-generation benchmark an agent relies on should be checked for this leak.

### Gaps
- I could not confirm from fetched pages that "PBT-GPT" is the name used in v1 of Vikram et al. Secondary literature uses that label for this line of work. No separate PBT-GPT paper with distinct numbers was found.
- Agentic PBT does not break down bugs by property type, so there is no per-type yield.
- PGS: I could not retrieve which LLMs and benchmarks produced the v1 or v2 numbers.
- TOGA/TOGLL comparison figures: the 0.38% and 47% numbers come from search summaries, not full-text reads.
- No 2026 replication of Vikram's validity/soundness study with frontier models (e.g., Opus 5) was found beyond the coverage-only multi-domain study.

## 2. How do PBT, differential and metamorphic testing compare with example-based unit tests for catching LLM code bugs? (EvalPlus/HumanEval+, MBPP+, LiveCodeBench, differential prompting, TrickCatcher, CodeT)

### Takeaway
Benchmark-style example tests miss a lot of wrong LLM code. EvalPlus's 80x test amplification cut pass@k by up to 19.3–28.9% and reordered model rankings. Differential and metamorphic methods built around LLM samples catch most remaining plausible-but-wrong programs (75–78% detection) at single-digit false-positive rates. In the only head-to-head PBT-vs-example study found (small, n=16), each caught 68.75% alone and 81.25% combined: they are complementary rather than ranked.

### Cited Findings
**Benchmark test inadequacy**
- EvalPlus / HumanEval+ (Liu, Xia, Wang, Zhang; arXiv 2305.01210, v3 30 Oct 2023) — [arXiv abs](https://arxiv.org/abs/2305.01210):
  - generated tests amplify HumanEval by 80x
  - across 26 LLMs including GPT-4 and ChatGPT, pass@k dropped by up to 19.3–28.9%
  - rankings flipped: WizardCoder-CodeLlama and Phind-CodeLlama beat ChatGPT on HumanEval+ but not on HumanEval
- MBPP+ has 35x more tests than MBPP. v0.2.0 removed broken tasks (399 → 378), which the maintainers say can shift pass@1 by about 4 points. Ground truths for tasks 459, 102 and 559 were later fixed (June 2024) — [EvalPlus GitHub](https://github.com/evalplus/evalplus)
- LiveCodeBench (Jain et al., arXiv 2403.07974; v2 6 Jun 2024) — [arXiv abs](https://arxiv.org/abs/2403.07974):
  - 400 problems published May 2023–May 2024, chosen to avoid contamination
  - beyond code generation, it includes self-repair, code execution and *test output prediction*, which directly measures whether a model can act as an oracle
  - the abstract reports contamination and HumanEval overfitting findings without figures

**PBT vs example-based tests**
- Tanaka et al., AIware 2025 (arXiv 2510.25297): Claude-4-sonnet wrote both PBTs and example-based tests for 16 HumanEval problems whose standard solutions failed extended tests. Bug detection: PBT 68.75%, example-based 68.75%, combined 81.25% — [arXiv abs](https://arxiv.org/abs/2510.25297)
- PGS: property-based feedback with minimal counterexamples beat TDD-style example-test feedback for refinement. v2 claims up to 13.4% pass@1 gain and 1.4–1.6x bug-fix rate over the strongest debugging baselines — [arXiv abs](https://arxiv.org/abs/2506.18315)

**Differential and metamorphic approaches**
- Differential Prompting (Li et al., ASE 2023; arXiv 2304.11686): ChatGPT infers the intent, generates program variants and differentially tests them against the buggy program. On QuixBugs it found correct failure-inducing tests 77.8% of the time, vs 28.8% for direct ChatGPT (2.7x the best baseline; Pynguin also a baseline) — [arXiv abs](https://arxiv.org/abs/2304.11686)
- TrickCatcher (Liu, Chen, ..., Harman et al., ACL 2025 main; arXiv 2404.10304) targets bugs in *plausible* programs, i.e., ones that pass existing tests. Datasets: TrickyBugs (366 human-written) and EvalPlus (151 AI-generated). Against SOTA baselines: recall 1.80x, precision 2.65x, F1 1.66x — [arXiv abs](https://arxiv.org/abs/2404.10304)
- Metamorphic Prompt Testing (Wang and Zhu, arXiv 2406.06864, Jun 2024): generate code from paraphrased prompts and cross-validate the versions. On HumanEval with GPT-4 it detected 75% of erroneous programs at an 8.6% false-positive rate — [arXiv abs](https://arxiv.org/abs/2406.06864)
- CodeT (Chen et al., arXiv 2207.10397): the model generates tests and code samples are ranked by "dual execution agreement". HumanEval pass@1 reached 65.8%, an 18.8-point absolute gain over code-davinci-002 — [arXiv abs](https://arxiv.org/abs/2207.10397)
- Fuzzers vs agentic PBT: domain-specific fuzzers beat Agentic-PBT on branch coverage for compilers and PostgreSQL but not for PyTorch — [arXiv 2610.34487](https://arxiv.org/abs/2610.34487)

### Inferences
- Up to roughly a quarter of "passing" benchmark solutions can be wrong under stronger tests (19.3–28.9% pass@k drop). A handful of example tests, LLM-written or not, should not be treated as a correctness signal for AI code.
- The strongest measured detectors for plausible-but-wrong LLM code all compare *multiple independent behaviours*: variants, paraphrase-derived programs, test/code agreement. That is differential or metamorphic, not single-oracle. The caveat is correlated errors (Section 4).
- Example tests and PBTs found different bugs in the Tanaka study, so the cheapest gain is to run both.

### Gaps
- No large controlled study (hundreds of tasks, modern models) comparing PBT, example-based and differential testing on the same LLM-generated bugs was found. Tanaka et al. used only 16 problems.
- No EvalPlus-style figure for how many "passing" LiveCodeBench solutions are wrong was found.
- MBPP+ pass@k drop figures specific to MBPP+ were not retrieved, only the 35x amplification.

## 3. How often are LLM-written unit tests wrong or tautological (encoding the implementation's bugs)? Mutation-score evidence (MuTAP, TestGen-LLM, ACH)

### Takeaway
LLM-written tests generated *from code* mostly assert what the code does, not what it should do. On real SciPy/Qiskit/pandas PRs, fault-enforcing tests outnumbered fault-revealing ones about 3–4x (8–17% vs 2.4–4.8%). 83–92% of those fault-enforcing tests stayed green through later commits. Industrial systems that ship LLM tests rely on aggressive execution filters plus mutation guidance. Even then only about 57% of candidates pass reliably and about 25% add coverage.

### Cited Findings
**Tests that encode bugs**
- Charoosaei, Richter, Papadakis, "On the Risks of using LLM-Generated Tests for Regression Testing" (arXiv 2610.11835, 8 Oct 2026). On 145 PRs from SciPy, Qiskit and pandas — [arXiv abs](https://arxiv.org/abs/2610.11835):
  - 8%–17% of generated tests were fault-enforcing (they assert the faulty behaviour)
  - only 2.4%–4.8% were fault-revealing
  - after several later commits, 83%–91% of fault-enforcing tests were still relevant and passing
  - with all PRs' faults combined, 83%–92% stayed enforced to the end of history
  - developer-written suites detected only 14%–30% of these enforced faults
  - the authors warn that without manual validation such tests "may encode faulty behavior as expected behavior"
- The same paper (per search summary) cites earlier work showing tests generated from faulty code cut fault detection from 25% to about 14% on function-level benchmarks (snippet-level) — [arXiv 2610.11835](https://arxiv.org/pdf/2610.11835)
- Konstantinou, Degiovanni, Papadakis, "Can we find bugs using LLM-generated oracles?" (arXiv 2410.21136; v1 28 Oct 2024, v2 5 Oct 2026) — [arXiv abs](https://arxiv.org/abs/2410.21136):
  - 24 Java repos; LLM oracles "mainly capture the actual program behavior"
  - LLMs are better at generating oracles than classifying them
  - LLM oracles still have higher fault-detection potential than EvoSuite's
  - per search summary: four LLMs; classification accuracy on correct assertions drops when the code is buggy (snippet-level) — [arXiv HTML](https://arxiv.org/html/2410.21136)
- Zhao, Zhou, Cohen, "Evaluating and Mitigating the Misguidance Effect of Buggy Code in LLM-Generated Unit Tests" (ISSTA 2026, PACMSE Vol. 3 ISSTA113; arXiv 2607.22883, 24 Jul 2026) — [arXiv abs](https://arxiv.org/abs/2607.22883):
  - buggy code in the prompt increases "misguided" tests (pass on buggy, fail on fixed) and suppresses bug-finding tests
  - proposed fix: replace the code under test in the prompt with an LLM-generated specification docstring
  - search summaries report 11 LLMs and real Java methods, with about 137.69 misguided tests on average from buggy input vs 16.46 from fixed input, and 104.15 effective tests (snippet-level, not confirmed on the abstract page) — [Pith summary](https://pith.science/paper/2607.22883); [bytez](https://bytez.com/docs/arxiv/2607.22883/paper)
- Counter-signal: "From Business Requirements to Test Assertions" (arXiv 2607.10277) used 10 Defects4J Lang bugs and 5 LLMs. Oracles generated *from requirements* aligned more with the requirement-derived gold standard than with the buggy system. Small sample (snippet-level) — [arXiv HTML](https://arxiv.org/html/2607.10277v1)

**Raw quality of LLM tests in industry**
- Meta TestGen-LLM (Alshahwan et al., FSE 2024; arXiv 2402.09171) — [arXiv abs](https://arxiv.org/abs/2402.09171):
  - on Instagram Reels and Stories, 75% of generated tests built, 57% passed reliably and 25% increased coverage
  - 11.5% of classes it was applied to were improved
  - engineers accepted 73% of the surviving recommendations
  - implication: about 43% of generated tests were filtered out as non-building, failing or flaky
- Meta ACH, "Mutation-Guided LLM-based Test Generation at Meta" (Foster, Gulati, Harman et al.; arXiv 2501.12862, 22 Jan 2025; FSE 2025 Industry) — [arXiv abs](https://arxiv.org/abs/2501.12862):
  - 10,795 Android Kotlin classes across 7 platforms
  - 9,095 targeted mutants yielded 571 privacy-hardening tests
  - 73% of tests accepted in Messenger/WhatsApp test-a-thons; 36% judged privacy-relevant
  - the LLM equivalent-mutant detector scored precision 0.79 / recall 0.47, rising to 0.95 / 0.96 with simple pre-processing

**Mutation-guided generation in research**
- MuTAP (Dakhel et al.; arXiv 2308.16557, 31 Aug 2023) feeds surviving mutants back into the prompt — [arXiv abs](https://arxiv.org/abs/2308.16557):
  - detected up to 28% more faulty human-written snippets
  - 17% of those were missed by both Pynguin and zero/few-shot LLMs
  - mutation score 93.57% on synthetic buggy code
  - the abstract notes LLM tests "may suffer from syntactic or functional errors" without giving rates

### Inferences
- Generating regression or unit tests by showing the LLM the implementation is essentially snapshot testing. It locks in current behaviour, bugs included. For verifying *new* AI-generated code, tests should come from the spec or intent. Hide the implementation, or use a spec-docstring intermediary as in Zhao et al.
- The fault-enforcing:fault-revealing ratio (about 3–4:1) means a naive "generate tests, keep the passing ones" loop is more likely to hide a bug than expose it.
- Mutation analysis is the practical check against tautological tests: a test that kills no relevant mutant adds no evidence. Meta's results show this works at industrial scale once equivalent mutants are filtered.

### Gaps
- No study was found that measures "tautological" assertions (e.g., `assert f(x) == f(x)` or asserting the output just computed) as a separate category with a frequency.
- Exact model names for Charoosaei et al. and Zhao et al. were not on the abstract pages.

## 4. Independent re-implementation (N-version / cross-checking) as an oracle — evidence and correlated-error caveats

### Takeaway
Cross-checking against independently generated implementations helps a lot: majority-vote triples cut mean failures about 3x in a 2026 Knight–Leveson replication with coding agents. But LLM versions are far from independent. Ensembles capture only about 0.43–0.44 of the reliability gain independence would give, under 0.3 for same-model ensembles. Across 350+ LLMs, when two models both err they give the same wrong answer about 60% of the time. Diversity of model, provider and language helps only partially.

### Cited Findings
- Ron, Baudry, Monperrus, "N-Version Programming with Coding Agents" (arXiv 2606.20158, 18 Jun 2026). 48 agent-generated implementations of the Knight–Leveson Launch Interceptor Program spec, run on 1,000,000 random inputs against a shared oracle — [arXiv abs](https://arxiv.org/abs/2606.20158):
  - mean failure count fell from 387.44 (single version) to 130.99 (majority-vote 3-version units)
  - 11,844 N-version units showed zero observed failures
  - the authors report "substantial common-mode failure"
  - per search summary: among the 24 versions with nonzero failure rates, simultaneous failures significantly exceeded what independence predicts (snippet-level) — [arXiv PDF](https://arxiv.org/pdf/2606.20158)
- Nogueira, Pattabiraman, Vieira, Campos, "A Systematic Methodology for Evaluating Failure Independence in LLM-Generated Code" (arXiv 2607.02808, 2 Jul 2026). 224 problems, 12 LLMs, 5 languages, 3 prompting strategies — [arXiv abs](https://arxiv.org/abs/2607.02808):
  - 3- and 5-version ensembles realised 0.43 and 0.44 of the gain achievable under independence; same-model ensembles fell below 0.3
  - same-model implementations were structurally very similar; different models were more diverse but still failed on the same tests far more than chance
  - manual analysis found different failure patterns often share root causes
  - conclusion: LLM code does not satisfy NVP's failure-independence assumption
- Kim, Garg, Peng, Garg, "Correlated Errors in Large Language Models" (ICML 2025; arXiv 2506.07962). Over 350 LLMs — [arXiv abs](https://arxiv.org/abs/2506.07962):
  - on one leaderboard, "models agree 60% of the time when both models err"
  - shared architecture or provider drives correlation
  - "larger and more accurate models have highly correlated errors" even across providers
- Campos et al. (IFIP WG 10.4 research report slides): language-forced diversity improves reliability, but implementations still often fail on the same inputs (snippet-level) — [IFIP RR-9 Campos](https://webhost.laas.fr/TSF/IFIPWG/Workshops&Meetings/90/ResearchReports/RR-9-Campos.pdf)
- Galápagos (arXiv 2408.09536) generates N-version variants with LLMs and verifies them with formal program-equivalence checking rather than trusting diversity alone — [arXiv HTML](https://arxiv.org/html/2408.09536v3)
- Positive evidence for agreement-based oracles on benchmarks:
  - CodeT's dual execution agreement: 65.8% HumanEval pass@1 (+18.8 points over code-davinci-002) — [arXiv abs](https://arxiv.org/abs/2207.10397)
  - Metamorphic Prompt Testing: 75% detection at 8.6% FP on GPT-4 HumanEval — [arXiv abs](https://arxiv.org/abs/2406.06864)
  - Differential Prompting: 77.8% vs 28.8% on QuixBugs — [arXiv abs](https://arxiv.org/abs/2304.11686)

### Inferences
- A disagreement between two LLM implementations is a strong bug signal. Agreement is weak evidence of correctness, especially between samples of the same model. Expect the cross-check to miss bugs where all models share a misreading of the spec, the "common-mode" failures.
- To get the most out of N-version checks: use different model families and providers, and different languages or paradigms (e.g., a brute-force or naive reference vs the optimised version). Then confirm disagreements against the spec or a human.
- A brute-force or obviously correct reference, even if slow, is usually a better oracle than a second "clever" LLM implementation. Hypothesis's `equivalent()` (e.g., fast sort vs `sorted()`) packages this pattern.

### Gaps
- No study was found that directly quantifies how much a *brute-force reference written by the LLM* (vs a second optimised implementation) reduces common-mode failure.
- Per-model and per-language numbers in Nogueira et al. were not on the abstract page.

## 5. Which property types are most productive? (round-trip, invariants, idempotence, model-based/stateful, metamorphic, oracle comparison)

### Takeaway
No study ranks property types by bug yield for LLM-written PBTs. The available evidence is qualitative. The most bug-dense categories in agentic PBT were serialization round-trips, numeric invariants (domain/range, precision) and cache/implementation equivalence. Simple universal invariants (ordering, non-negativity, output format) are what LLMs get right most often. Properties needing complex assertions (graph algorithms) or structured input generators (compilers, databases) are where LLM PBTs are weakest.

### Cited Findings
- Agentic PBT's prompt steers the agent toward invariants, round-trip, inverse operations, multiple implementations (oracle comparison), idempotence, commutativity, confluence, metamorphic properties and single-entry-point crash tests. It gives no per-type bug breakdown — [arXiv HTML](https://arxiv.org/html/2510.09907v1)
- Agentic PBT's abstract lists the main bug families as serialization failures (round-trip), numerical precision errors and flawed cache implementations. The cache family is equivalence or model-based: cached vs uncached behaviour — [arXiv abs](https://arxiv.org/abs/2510.09907)
- Concrete bug-to-property mapping in agentic PBT — [arXiv HTML](https://arxiv.org/html/2510.09907v1):
  - `numpy.random.wald`: negative samples violate a range invariant
  - `slice_dictionary`: repeated chunk, which a partition/round-trip "chunks reassemble to the original" check exposes
  - `item_hash`: all lists hash the same, a hash-distinctness invariant
  - `tokenizers`: malformed HSL string, an output-format invariant
- Ghostwriter templates show which properties can be inferred mechanically, with no LLM: round-trip, idempotence, equivalence/differential, algebraic laws (associativity, commutativity, identity, distributivity), NumPy ufunc broadcasting, and a crash-only `fuzz()` fallback — [Hypothesis docs](https://hypothesis.readthedocs.io/en/latest/reference/integrations.html)
- Crash-only and "no exception" oracles are a surprisingly strong baseline. In Liu et al. (ISSTA 2023), a NoException baseline found 61% of the bugs TOGA found at twice the precision (snippet-level) — [arXiv 2305.17047](https://arxiv.org/abs/2305.17047v1)
- PGS's examples of effective feedback are simple high-level properties such as "output of a sort is non-decreasing" — [arXiv abs](https://arxiv.org/abs/2506.18315)
- Vikram et al. — [arXiv HTML v2](https://arxiv.org/html/2307.04346v2):
  - `networkx` properties were harder to kill because they need complex assertions
  - native libraries (`statistics`, `datetime`) had higher mutation scores
  - unsoundness often came from hallucinated preconditions, such as assuming graphs are undirected
- Metamorphic relations — [arXiv 2406.06864](https://arxiv.org/abs/2406.06864); [arXiv 2401.17019](https://www.arxiv.org/pdf/2401.17019) (snippet-level for the latter):
  - Metamorphic Prompt Testing applies MRs at the *prompt/program* level (paraphrase-equivalence) to reach 75% detection at 8.6% FP
  - GPT-4 can derive executable MRs from requirements
- Structured-input domains: fuzzers beat Agentic-PBT on compilers and PostgreSQL. Propilot builds tensor-algebra "property skeletons" for DL compilers to cut invalid LLM-generated PBTs — [arXiv 2610.34487](https://arxiv.org/abs/2610.34487); [arXiv 2606.06747](https://arxiv.org/html/2606.06747) (latter snippet-level)

### Inferences
- A practical priority order, from the evidence:
  1. Crash/exception freedom over the valid input domain (cheap, high precision)
  2. Round-trip and inverse pairs (serialize/parse, encode/decode)
  3. Equivalence against a simple or brute-force reference, or the pre-change version (differential)
  4. Domain and range invariants and output-format checks
  5. Algebraic laws (idempotence, commutativity, associativity) where the API claims them
  6. Metamorphic relations for code without a clear oracle (numeric, ML, search)
  7. Model-based/stateful tests for caches, data structures and APIs with state

  This is an inference: no paper ranks these.
- Properties with hidden preconditions (graph directedness, calendar edge cases) are where LLM-written assertions are most often unsound. Agents should state preconditions explicitly and check them against the docs.

### Gaps
- No measured per-property-type yield (bugs found, false-positive rate) for LLM-written PBTs was found for 2023–2026.
- No LLM-specific study of stateful/model-based PBT (Hypothesis `RuleBasedStateMachine`, fast-check `commands`) quality was found. The only evidence is the cache-implementation bug family in agentic PBT.

## 6. Practical recipes an AI agent can follow (evidence-backed)

### Takeaway
The measured wins share one pattern. Derive checks from intent rather than from the implementation. Generate many candidate tests or properties and filter them hard: run them, check against mutants, drop flaky ones. Use differential or metamorphic comparisons with *diverse* references. Feed back minimal counterexamples. Treat agreement as weak evidence and disagreement as strong evidence.

### Cited Findings
- **Write tests from spec or intent, not from code.**
  - Buggy code in the prompt makes misguided tests more common. Replacing the code with an LLM-written spec docstring reduces them — [arXiv 2607.22883](https://arxiv.org/abs/2607.22883)
  - Code-derived LLM tests "mainly capture the actual program behavior" — [arXiv 2410.21136](https://arxiv.org/abs/2410.21136)
  - Code-derived regression tests were 8–17% fault-enforcing vs 2.4–4.8% fault-revealing — [arXiv 2610.11835](https://arxiv.org/abs/2610.11835)
- **Two-stage property prompting.** First list properties from the docs, then write one test per property. This raised GPT-4 valid-and-sound from 25.5% to 41.7% and Claude-3-Opus from 7.4% to 31.0% — [arXiv HTML v2](https://arxiv.org/html/2307.04346v2)
- **Sample and filter.** Expect about 2.4 samples per valid and sound PBT for the best 2024 config — [arXiv abs](https://arxiv.org/abs/2307.04346). Meta's TestGen-LLM keeps only tests that build, pass reliably on repeated runs and add coverage (75% → 57% → 25% survival) — [arXiv abs](https://arxiv.org/abs/2402.09171)
- **Mutation-check every generated test suite.**
  - Use surviving mutants to prompt for stronger tests (MuTAP: up to 28% more real faults found, MS 93.57%) — [arXiv abs](https://arxiv.org/abs/2308.16557)
  - Target mutants at the concern you care about and filter equivalent mutants with an LLM plus pre-processing (ACH: precision/recall 0.95/0.96) — [arXiv abs](https://arxiv.org/abs/2501.12862)
- **Counterexample-driven repair loop with shrinking.** Feed the minimal failing input from a property check back to the generator (PGS: >64% fix rate on initially failed problems; 1.4–1.6x bug-fix rate over the strongest debugging baselines) — [arXiv abs](https://arxiv.org/abs/2506.18315)
- **Differential testing against variants or a reference.**
  - Have the LLM infer intent and write alternative implementations, then search for inputs where they disagree (77.8% vs 28.8% on QuixBugs) — [arXiv abs](https://arxiv.org/abs/2304.11686)
  - TrickCatcher does the same for plausible programs (recall 1.80x, precision 2.65x) — [arXiv abs](https://arxiv.org/abs/2404.10304)
  - Hypothesis `equivalent()` scaffolds the test — [Hypothesis docs](https://hypothesis.readthedocs.io/en/latest/reference/integrations.html)
- **Metamorphic cross-checks across paraphrased prompts.** 75% detection at 8.6% FP for GPT-4 on HumanEval — [arXiv abs](https://arxiv.org/abs/2406.06864)
- **Agreement ranking between generated code and generated tests** (CodeT: +18.8 points pass@1) — [arXiv abs](https://arxiv.org/abs/2207.10397)
- **Diversify references.**
  - Same-model ensembles capture under 0.3 of the independence gain, mixed ensembles about 0.43–0.44 — [arXiv abs](https://arxiv.org/abs/2607.02808)
  - Errors correlate even across providers — [arXiv abs](https://arxiv.org/abs/2506.07962)
  - Majority-vote triples still cut failures about 3x — [arXiv abs](https://arxiv.org/abs/2606.20158)
- **Run both PBT and example tests.** In the Tanaka study they were complementary (68.75% each, 81.25% combined) — [arXiv abs](https://arxiv.org/abs/2510.25297)
- **Triage before claiming a bug.**
  - Agentic PBT reports were only 56% valid (32% worth reporting), with a 30–58% false discovery rate CI. Intent ambiguity is the main false-positive source.
  - A scoring rubric raised top-ranked validity to 86%.

  — [arXiv HTML](https://arxiv.org/html/2510.09907v1)
- **Budget.** Agentic PBT cost about $5.56 per report and about $9.93 per valid bug, at roughly 8.8 min per module with Claude Opus 4.1 (Oct 2025) — [arXiv HTML](https://arxiv.org/html/2510.09907v1)
- **Don't over-trust weak suites.** Up to 19.3–28.9% pass@k inflation on HumanEval — [arXiv abs](https://arxiv.org/abs/2305.01210)
- **Use framework scaffolding.** Ghostwriter templates (roundtrip, idempotent, equivalent, binary_operation, fuzz) are starting points that need human or agent completion — [Hypothesis docs](https://hypothesis.readthedocs.io/en/latest/reference/integrations.html). Kiro maps requirements to Hypothesis/fast-check properties but routes external-service or non-deterministic requirements to mocks or example tests — [Kiro docs](https://kiro.dev/docs/specs/correctness/)

### Inferences
Suggested agent recipe, synthesised from the cited evidence; the ordering is the researcher's inference:
1. Extract the spec: docstring, requirements, examples. Hide the implementation from the test-writing step.
2. List properties in a separate step, one per line. Tag each by type (crash-free, round-trip, reference-equivalence, invariant, algebraic, metamorphic, stateful) and state preconditions explicitly.
3. Write one Hypothesis or fast-check test per property, plus a few example tests for known edge cases.
4. Filter: run each test several times and discard flaky or crashing generators. Run against the candidate code *and* a set of mutants; drop tests that kill nothing.
5. Build a slow, obviously correct reference, ideally from a different model or in a different language or paradigm. Run the PBT generators through an equivalence check.
6. On failure, shrink to the minimal counterexample. Decide whether code, property or reference is wrong by checking against the spec, not against the code. Only then repair.
7. Never promote code-derived snapshot tests to regression tests without spec or human validation.
8. Report residual risk: property coverage is typically low (about 20% in 2024 studies), and agreement among LLM references is weak evidence.

### Gaps
- No end-to-end evaluation of a full recipe like the one above (spec-only tests + mutation filter + diverse reference + shrinking) on a standard benchmark was found. The steps are individually supported but not jointly measured.
- No cost or latency comparison between PBT-based and example-based verification loops for agents was found beyond agentic PBT's per-bug cost.
