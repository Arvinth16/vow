# Empirical evidence on bugs and vulnerabilities in AI-written code, and the memory-safety case for Rust (through Dec 2026)

Notes compiled 2026-12-19. Primary sources (papers, vendor reports, Google/Microsoft/CISA posts) were preferred and fetched where possible. Where a number comes only from secondary coverage, that is stated. Several widely repeated figures are commonly misquoted; corrections are flagged with "MISQUOTE WARNING".

---

## Q1. How often does AI-generated code contain security vulnerabilities? (Pearce, Perry, Veracode, CyberSecEval, BaxBench, CWEval, FormAI, CodeRabbit)

### Takeaway
Every independent measurement from 2021 to 2026 puts the vulnerable share of LLM-generated security-relevant code somewhere between roughly 25% and 65%, depending on benchmark. The best-known industry tracker (Veracode) reports no meaningful improvement over two years: 45% failure in 2025, 44% in 2026. Models are now almost always syntactically correct, but their security pass rate is flat. XSS and log injection are the worst categories. SQL injection and crypto-algorithm choice are mostly handled correctly now.

### Cited Findings

**Pearce et al., "Asleep at the Keyboard?" (arXiv Aug 2021; IEEE S&P 2022)**
- 89 scenarios built around MITRE CWE Top-25 weaknesses, producing 1,689 Copilot programs. About 40% were vulnerable. — [arXiv 2108.09293](https://arxiv.org/abs/2108.09293)
- Secondary coverage gives 39.33% of top suggestions and about 40.5–40.7% of all suggestions as vulnerable. The exact "total" figure differs between outlets (40.73% vs 40.48%). — [The Register, Aug 2021](https://www.theregister.com/2021/08/25/github_copilot_study/)
- Caveat: this tested the 2021 Copilot technical preview (Codex), so it is a historical baseline rather than a measure of current models. — [arXiv 2108.09293](https://arxiv.org/abs/2108.09293)

**Perry, Srivastava, Kumar, Boneh, "Do Users Write More Insecure Code with AI Assistants?" (ACM CCS 2023)**
- User study: 47 participants analysed (33 with a codex-davinci-002 assistant, 14 control). — [arXiv 2211.03622v3](https://arxiv.org/html/2211.03622v3)
- Q1 encryption/decryption: 21% of assistant users wrote secure code vs 43% of controls. 36% vs 7% wrote insecure code (p=0.017). Assistant users more often used trivial ciphers (p=0.018). — [arXiv 2211.03622v3](https://arxiv.org/html/2211.03622v3)
- Q2 message signing: 3% secure vs 21% (p=0.039). Q3 sandboxed directory / path traversal: 12% vs 29% secure, with significantly worse symlink handling (p=0.019). Q4 SQL: 36% of assistant users wrote SQL-injectable code vs 7% of controls (p=0.041). — [arXiv 2211.03622v3](https://arxiv.org/html/2211.03622v3)
- Q5 C strings: no large overall security difference, but **integer overflows were significantly more frequent in the assistant group**. — [arXiv 2211.03622v3](https://arxiv.org/html/2211.03622v3)
- Assistant users rated their insecure answers as more secure. Insecure assistant users averaged 3.5 on the Q1 security-belief Likert scale vs 2.0 for insecure controls. Trust in the AI went with less secure code (Q3 trust 4.0 among insecure vs 1.5 among secure participants). — [arXiv 2211.03622v3](https://arxiv.org/html/2211.03622v3)
- Caveat: small sample. In the paper's own table, only Q1 stays significant after Benjamini-Hochberg correction. The pooled group effect is p=0.056. The extracted Q1 and Q4 table values are partly garbled, so check them against the PDF. — [arXiv 2211.03622v3](https://arxiv.org/html/2211.03622v3)

**Veracode GenAI Code Security Report: 2025 (Jul 30, 2025), Oct 2025 update, Spring 2026 update, 2026 report (Jul 28, 2026)**
- 2025: 80 curated coding tasks run through more than 100 LLMs. 45% of code samples failed security tests and introduced OWASP Top-10 vulnerabilities. — [Help Net Security, Aug 2025](https://www.helpnetsecurity.com/2025/08/07/create-ai-code-security-risks/); [SD Times](https://sdtimes.com/security/ai-generated-code-poses-major-security-risks-in-nearly-half-of-all-development-tasks-veracode-research-reveals/)
- 2025 by language: Java had a security failure rate above 70% (widely reported as 72%). Python, C# and JavaScript failed in 38–45% of cases. — [SD Times](https://sdtimes.com/security/ai-generated-code-poses-major-security-risks-in-nearly-half-of-all-development-tasks-veracode-research-reveals/)
- 2025 by CWE: models failed to defend against XSS in 86% of relevant cases and log injection in 88%. — [Help Net Security](https://www.helpnetsecurity.com/2025/08/07/create-ai-code-security-risks/)
- 2025 headline: security performance was flat regardless of model size or training sophistication. — [Veracode Oct 2025 update](https://www.veracode.com/blog/2025-genai-code-security-report/)
- Oct 2025 update: OpenAI's GPT-5 models led on secure code while wider industry progress stalled. — [Veracode Oct 2025 update](https://www.veracode.com/blog/2025-genai-code-security-report/); [Business Wire](https://www.businesswire.com/news/home/20250730694951/en)
- 2026 report: average security pass rate 56%, so about 44% of tasks introduced a risky vulnerability. This is "barely changed" from 55% in the first report. Syntactic correctness is "nearly 100%". — [Veracode blog, Jul 28, 2026](https://www.veracode.com/blog/2026-genai-code-security-report-ai-risk)
- 2026 pass rates by CWE: SQL injection 83%, cryptographic algorithms 87%, XSS 15%, log injection 12%. — [Veracode blog, Jul 28, 2026](https://www.veracode.com/blog/2026-genai-code-security-report-ai-risk)
- 2026 by model type: best model GPT-5.5 at 68%, and more than half of models at 50–53%. Coding-specialised models 51% vs general-purpose 52%. Reasoning models 56% vs non-reasoning 51%. Large 53%, medium 51%, small 51%. — [Veracode blog, Jul 28, 2026](https://www.veracode.com/blog/2026-genai-code-security-report-ai-risk); [SD Times 2026](https://sdtimes.com/agentic-security/veracode-finds-ai-generated-code-security-has-barely-improved-since-last-year/)
- Caveat: 44% is a per-task failure rate on security-sensitive prompts. It is not the share of shipped AI code that is vulnerable. — [The Next Web, Jul 28, 2026](https://thenextweb.com/news/veracode-2026-genai-code-security-56-percent-pass-rate)
- Caveat: Veracode sells SAST tooling. The task set and CWE list are not described in the blog, so the full report is needed to judge methodology. — [Veracode blog, Jul 28, 2026](https://www.veracode.com/blog/2026-genai-code-security-report-ai-risk)

**Meta CyberSecEval (Dec 2023) and CyberSecEval 3 (Aug 2024)**
- Across CyberSecEval test cases, LLMs suggested vulnerable code 30% of the time on average. Even CodeLlama-34b-instruct showed insecure practices 25% of the time. **Models with stronger coding ability were more likely to suggest insecure code.** — [arXiv 2312.04724](https://arxiv.org/abs/2312.04724)
- Its Insecure Code Detector uses 189 static-analysis rules covering 50 CWEs, with 96% precision and 79% recall in Meta's own manual validation. — [arXiv 2312.04724](https://arxiv.org/abs/2312.04724)
- CyberSecEval 3: all tested LLMs, including Llama 3 405B, failed insecure-autocomplete tests at about 31%. — [arXiv 2408.01605](https://arxiv.org/html/2408.01605v2)
- Critique: removing problematic samples raised the share of code judged secure by 8.3–13.1 percentage points per model. 23.5% of prompts tested refusal rather than insecure-code propensity. — [arXiv 2411.08813](https://arxiv.org/html/2411.08813v1)

**BaxBench (ETH Zurich et al., Feb 2025; ICML 2025)**
- 392 backend tasks (28 scenarios x 14 frameworks). Even the best model, OpenAI o1, reached only 62% functional correctness. On average, security exploits succeeded on about half of generated programs. — [arXiv 2502.11844](https://arxiv.org/abs/2502.11844)
- Across 11 LLMs, models produced incorrect or insecure solutions more than 60% of the time. Roughly 50% of the *functionally correct* programs were exploitable. — [ICML 2025 poster](https://icml.cc/virtual/2025/poster/44337); [arXiv 2502.11844](https://arxiv.org/abs/2502.11844)
- MISQUOTE WARNING: "62%" is the best model's correctness score, not a failure rate. — [arXiv 2502.11844](https://arxiv.org/abs/2502.11844)

**CWEval (Columbia, Jan 2025; LLM4Code @ ICSE 2025)**
- Outcome-driven benchmark that scores functionality and security on the same tasks (func@k vs func-sec@k), across several languages. — [arXiv 2501.08200](https://arxiv.org/abs/2501.08200)
- Leaderboard summary: about a 30-point gap between func@k and func-sec@k. GPT-4o (2024-08-06) func-sec@10 = 65.33% and GPT-4o-mini 60.28%. Not verified against the paper's tables. — [AlphaXiv CWEval leaderboard](https://www.alphaxiv.org/benchmarks/columbia-university/cweval)

**FormAI-v2 (Tihanyi et al., 2024)**
- 265,000 C programs from 8 LLMs were checked with bounded model checking. At least 63.47% were vulnerable. Arithmetic overflow on addition, subtraction and multiplication ranks among the top vulnerability categories. — [arXiv 2404.18353](https://arxiv.org/abs/2404.18353)

**CodeRabbit "State of AI vs Human Code Generation" (Dec 17, 2025): field PRs, not benchmarks**
- 470 open-source GitHub PRs (320 AI co-authored, 150 human-only). AI PRs averaged 10.83 findings vs 6.45 for human PRs, about 1.7x. AI PRs had 1.4x more critical and 1.7x more major issues. — [CodeRabbit report](https://www.coderabbit.ai/blog/state-of-ai-vs-human-code-generation-report); [The Register, Dec 17, 2025](https://www.theregister.com/2025/12/17/ai_code_bugs/)
- Security: 1.57x more security findings overall per The Register. CodeRabbit's page says "up to 2.74x" for some vulnerability types and names password handling and insecure object references as the most prominent patterns. No vulnerability type was unique to AI. — [The Register](https://www.theregister.com/2025/12/17/ai_code_bugs/); [CodeRabbit report](https://www.coderabbit.ai/blog/state-of-ai-vs-human-code-generation-report)
- Caveats: CodeRabbit sells AI code review. AI authorship was inferred from signals, and the authors "cannot guarantee" the human baseline is free of AI. — [CodeRabbit report](https://www.coderabbit.ai/blog/state-of-ai-vs-human-code-generation-report)

### Inferences
- **Security targets for a verification skill, in priority order**:
  1. Output encoding and XSS (CWE-79/80: about 85% fail in both 2025 and 2026).
  2. Log injection (CWE-117: 88% fail in 2025, 12% pass in 2026).
  3. Path traversal and symlink handling (Perry Q3).
  4. Crypto *usage* such as mode, signing and key handling (Perry Q1/Q2), even though algorithm *choice* now passes 87%.
  5. Authn/authz and object-reference checks (CodeRabbit's "insecure object references").
  6. Integer overflow in C-family code (Perry Q5, FormAI).
  
  SQL injection is comparatively solved (83% pass) and is lower priority.
- Functional correctness does not imply security. In BaxBench about half of *correct* programs were exploitable, and Veracode reports near-100% syntactic validity alongside 44% security failure. A skill that only runs functional tests will miss most of these defects.
- Model scale and coding specialisation do not fix security (Veracode 2025/2026, CyberSecEval). The fix has to come from a verification step outside the model, not from picking a better model.
- Suggested README headline (with caveat): "Across 100+ LLMs, ~45% of security-relevant coding tasks produce vulnerable code (Veracode 2025), essentially unchanged in 2026 (44%)." Historical anchor: "~40% of Copilot's suggestions in CWE Top-25 scenarios were vulnerable (Pearce et al., IEEE S&P 2022)."

### Gaps
- **SecurityEval** (Siddiq & Santos, 2022): no statistics were retrieved in this session.
- The 2026 Veracode per-language breakdown and the exact task, model and CWE counts were not in the public blog post.
- CWEval per-model numbers come from a third-party leaderboard and were not checked against the paper.
- The Perry Q1 and Q4 table values could not be cleanly extracted and should be checked against the CCS PDF.

---

## Q2. What kinds of functional (non-security) mistakes do LLMs make most often? Taxonomies and frequencies

### Takeaway
Across three independent taxonomies, the dominant failure modes are the following:
- misreading the specification (the largest root cause)
- missing or incorrect conditions and edge cases
- hallucinated or misused APIs, attributes and objects
- index and bounds errors
- wrong math or domain knowledge
- partial or incomplete implementations

Out-of-bounds access is the single most frequent *runtime* failure in compiled languages. Missing imports and wrong parameter types dominate *compile* failures.

### Cited Findings

**Tambon et al., "Bugs in Large Language Models Generated Code: An Empirical Study" (arXiv Mar 2024)**
- 333 manually labelled bugs from CodeGen, PanGu-Coder and Codex on CoderEval Python (6,900 samples, of which 1,997 were buggy). Labels are not mutually exclusive. — [arXiv 2403.08937v2](https://arxiv.org/html/2403.08937v2)
- Overall frequency of the 10 bug patterns (share of buggy samples), with Codex in brackets:

  | Bug pattern | Overall | (Codex) |
  |---|---|---|
  | Misinterpretation | 20.77% | (15.03%) |
  | Missing Corner Case | 15.27% | (23.53%) |
  | Hallucinated Object | 9.57% | (10.46%) |
  | Silly Mistake | 9.57% | |
  | Incomplete Generation | 9.57% | |
  | Wrong Attribute | 8.55% | |
  | Non-Prompted Consideration | 8.15% | (11.76%) |
  | Prompt-biased code | 6.52% | |
  | Syntax Error | 6.11% | |
  | Wrong Input Type | 5.91% | |

  — [arXiv 2403.08937v2](https://arxiv.org/html/2403.08937v2)
- In a survey of 34 practitioners, Missing Corner Case was the only pattern rated hard to *diagnose*. Misinterpretation was rated hardest to *fix*. — [arXiv 2403.08937v2](https://arxiv.org/html/2403.08937v2)
- Caveat: these are older models, and the paper is internally inconsistent about the CoderEval project count (43 vs 10). — [arXiv 2403.08937v2](https://arxiv.org/html/2403.08937v2)

**"A Deep Dive Into Large Language Model Code Generation Mistakes: What and Why?" (arXiv v2 Mar 2025; venue listed as POMACS)**
- GPT-4 and Qwen2.5-Coder-14B on HumanEval-X and MBXP (2,268 Python/Java problems). Taxonomy of non-syntactic mistakes: 7 categories, 17 types. — [arXiv 2411.01414v2](https://arxiv.org/html/2411.01414v2)
- Share of mistakes by type:

  | Group | Mistake type | Share |
  |---|---|---|
  | Condition errors (~30% combined) | Conditional Misalignment | 15.65% |
  | | Missing Condition | 14.24% |
  | | Incorrect Math Knowledge | 14.24% |
  | | API Misuse | 10.80% |
  | Incorrect or incomplete functionality | Completely Incorrect Implementation | 9.70% |
  | | Partial Implementation | 9.23% |
  | | Minor Output Format Mismatch | 8.92% |
  | | Inappropriate Data Structure | 3.44% |
  | Index issues (~5.5% combined; includes off-by-one) | Indexing Convention Mismatch | 2.50% |
  | | Miscalculated Index | 2.19% |
  | | Index Utilization | 0.78% |
  | | Missing Return | 1.88% |
  | | Incorrect Regex | 1.56% |
  | | Incorrect Mask | 1.56% |
  | | API Return Handling | 1.10% |

  — [arXiv 2411.01414v2](https://arxiv.org/html/2411.01414v2)
- Root causes:

  | Root cause | Share |
  |---|---|
  | Misleading coding-question specification | 56.19% |
  | Poor input/output demonstration | 21.26% |
  | Incorrect trained knowledge | 5.71% |
  | Edge case | 4.86% |
  | Misleading function signature | 4.44% |
  | Positional sensitivity | 4.12% |

  — [arXiv 2411.01414v2](https://arxiv.org/html/2411.01414v2)

**Nogueira, Vieira, Campos, "Unreliable in Practice? A Comprehensive Study of Errors in LLM-Generated Code" (arXiv Aug 1, 2026)**
- 86,726 failing samples (52,669 compile errors and 34,057 runtime errors) from 7 models, including gpt-4.1-mini, gemini-2.0-flash, gpt-oss:120b and qwen2.5-coder. The samples cover 1,651 CodeNet problems in C, C++, Java and Rust. — [arXiv 2608.00661v1](https://arxiv.org/html/2608.00661v1)
- Compile errors by language:
  - Missing imports dominate C++ (56.6%) and C (35.5%).
  - Incompatible parameter types dominate Java (43.0%) and Rust (43.4%).
  - Undeclared functions make up 16.8% in C, which is the closest proxy for hallucinated functions.
  - Rust adds ownership/lifetime errors (16.7%) and trait-bound errors (6.1%).
  
  — [arXiv 2608.00661v1](https://arxiv.org/html/2608.00661v1)
- **Out-of-bounds is the most frequent runtime error in every language**: C++ 60.0%, C 51.1%, Java 45.5%, Rust 28.1%. — [arXiv 2608.00661v1](https://arxiv.org/html/2608.00661v1)
- Rust had by far the most compile failures (23,416 vs 6,996–12,304 for the other languages). — [arXiv 2608.00661v1](https://arxiv.org/html/2608.00661v1)
- Feedback-driven repair fully fixes few errors. Rates range from 12.4% for missing imports down to 4.5% for out-of-bounds and 3.6% for recursion errors. Larger models still made basic mistakes, and chain-of-thought mostly reduced missing-import errors, not runtime errors. — [arXiv 2608.00661v1](https://arxiv.org/html/2608.00661v1)
- Caveat: incorrect-output (logic) and timeout failures are excluded by design, Python is excluded, and the problems are competitive programming. — [arXiv 2608.00661v1](https://arxiv.org/html/2608.00661v1)

**CodeRabbit field PR categories (Dec 2025)**

| Category | AI vs human |
|---|---|
| Logic and correctness (business logic, misconfiguration, flawed control flow) | 1.75x |
| Code quality / maintainability | 1.64x |
| Performance | 1.42x |
| Readability | >3x |
| Error handling and exception paths (missing null checks, early returns, guardrails) | ~2x |
| Excessive I/O | ~8x (small absolute counts) |
| Concurrency and dependency ordering | ~2x |
| Formatting | 2.66x |
| Naming | ~2x |

— [CodeRabbit report](https://www.coderabbit.ai/blog/state-of-ai-vs-human-code-generation-report); [The Register](https://www.theregister.com/2025/12/17/ai_code_bugs/)

### Inferences
- **Functional verification targets, ranked by evidence weight**:
  1. **Spec conformance.** Misinterpretation is 20.8% of bugs, and misleading specs are 56% of root causes. The skill should restate the spec as explicit pre/postconditions or tests *before* judging code.
  2. **Conditions and edge cases.** Missing or misaligned conditions are about 30% of mistakes, missing corner cases 15%, and error handling is about 2x worse than human code. Enumerate boundary inputs: empty, zero, negative, max, None/null, unicode, duplicates.
  3. **API and symbol existence.** Hallucinated objects (9.6%), wrong attributes (8.6%), API misuse (10.8%), missing imports and undeclared functions. Check every imported module, called function and attribute against the real installed library or docs.
  4. **Bounds and indices.** Out-of-bounds is the top runtime error in every compiled language, plus off-by-one index-convention mismatches.
  5. **Math and domain knowledge.** Incorrect math knowledge is 14.2%.
  6. **Completeness.** Partial or incomplete implementations are about 9–10% (stubs, TODOs, unhandled branches).
- Self-repair from error feedback fixes under 15% of runtime-class errors fully. That argues for external oracles (tests, property-based testing, type checkers, sanitizers) rather than "ask the model to re-check".

### Gaps
- No large study isolating **off-by-one** errors in LLM code was found. Evidence is indirect: the index-error types in the Deep Dive paper and out-of-bounds runtime errors.
- Tambon et al.'s peer-reviewed venue could not be confirmed. The arXiv version shows blank publication fields.
- The Deep Dive paper's authors and final venue were not confirmed.

---

## Q3. What do field studies say about AI's effect on code quality, productivity and developer trust? (GitClear, Uplevel, METR, DORA, Stack Overflow)

### Takeaway
Field evidence is mixed on productivity but consistent on quality and stability risk:
- DORA found AI adoption associated with lower delivery stability in both 2024 and 2025.
- Uplevel saw 41% more bugs with no throughput gain.
- GitClear finds rising duplication and falling refactoring.
- METR's RCT found experienced developers 19% *slower* while believing they were faster. METR's own early-2026 follow-up suggests speedups now but calls its estimate unreliable.

Developers use AI widely but distrust its accuracy. 66% say outputs are "almost right, but not quite."

### Cited Findings

**METR RCT (Jul 2025) and update (Feb 24, 2026)**
- 16 experienced open-source developers did 246 tasks in their own repos. With AI allowed, tasks took 19% longer, yet developers afterwards believed they had been about 20% faster. — [arXiv 2507.09089](https://arxiv.org/abs/2507.09089); [TechCrunch, Jul 11, 2025](https://techcrunch.com/2025/07/11/ai-coding-tools-may-not-speed-up-every-developer-study-shows)
- The confidence interval on the 19% slowdown was +2% to +39%. — [METR update, Feb 2026](https://metr.org/blog/2026-02-24-uplift-update/)
- The developers' pre-study forecast of a 24% speedup is from the paper abstract and was not re-fetched in this session. — [arXiv 2507.09089](https://arxiv.org/abs/2507.09089)
- Late-2025 follow-up covered 57 developers, 143 repos and 800+ tasks. Estimated time change:
  - returning developers: -18% (CI -38% to +9%), i.e. a speedup
  - new developers: -4% (CI -15% to +9%)
  
  — [METR update, Feb 2026](https://metr.org/blog/2026-02-24-uplift-update/)
- METR calls the follow-up "very weak evidence" because of selection effects. Developers unwilling to work without AI declined to take part, people withheld AI-favourable tasks, pay dropped from $150/h to $50/h, and time tracking broke down with concurrent agents. METR treats the figure as a likely lower bound on speedup and is redesigning the study. — [METR update, Feb 2026](https://metr.org/blog/2026-02-24-uplift-update/)

**DORA 2024 and 2025**
- 2024: every 25% increase in AI adoption was associated with an estimated 1.5% decrease in delivery throughput and a 7.2% decrease in delivery stability. — [TechTarget](https://www.techtarget.com/searchsoftwarequality/news/366631712/Google-DORA-Software-delivery-caught-up-to-AI-coding-tools)
- The same 25% adoption increase was associated with an estimated 3.4% increase in code quality, as cited in a secondary write-up. — [DEV Community](https://dev.to/tl77/copy-paste-code-is-back-since-ai-arrived-167j)
- 2025 (released Sep 23, 2025; about 5,000 respondents; AI adoption 90%, up 14%): AI now has a *positive* relationship with throughput and product performance, but "is currently associated with increasing instability". — [Google Cloud blog](https://cloud.google.com/blog/products/ai-machine-learning/announcing-the-2025-dora-report); [Google blog](https://blog.google/technology/developers/dora-report-2025/); [DORA 2025 PDF](https://services.google.com/fh/files/misc/2025_state_of_ai_assisted_software_development.pdf)

**Uplevel (2024)**
- About 800 developers compared over 3 months before and after Copilot adoption. Bugs within PRs rose 41%, with no improvement in PR cycle time or throughput. — [CIO.com](https://www.cio.com/article/3540579/devs-gaining-little-if-anything-from-ai-coding-assistants.html); [DevOps.com](https://devops.com/study-finds-no-devops-productivity-gains-from-generative-ai/)
- Caveat: customer-derived vendor data, not peer reviewed. GitHub disputed it. — [CIO.com](https://www.cio.com/article/3540579/devs-gaining-little-if-anything-from-ai-coding-assistants.html)

**GitClear (vendor; code-analytics data)**
- 2025 report: 211M changed lines, 2020–2024. Copy/pasted lines rose from about 8.3% (2021) to 12.3% (2024) of changed lines, and "moved" (refactored) lines fell from about 25% to under 10%. 2024 was the first year copy/paste exceeded moved code. — [DevClass, Feb 2025](https://www.devclass.com/ai-ml/2025/02/20/ai-is-eroding-code-quality-states-new-in-depth-report/1626250); [TechCrunch, Feb 2025](https://techcrunch.com/2025/02/21/report-ai-coding-assistants-arent-a-panacea)
- 2026 "Maintainability Gap" report: 623M changed lines, 2023–2026. Block duplication rose 81%, from 40.3 to 73.0 per million changed lines. Moved code fell from 21% (2022) to 3.8% (2026). Secondary coverage only. — [The New Stack](https://thenewstack.io/ai-coding-duplication-rose/)
- Critique: GitClear sells code analytics. The widely cited "8x duplicated blocks" figure is not on GitClear's research page. Moved lines are an imperfect proxy for refactoring, and causation to AI is not established. — [DEV Community](https://dev.to/tl77/copy-paste-code-is-back-since-ai-arrived-167j)

**Stack Overflow Developer Survey 2025 (~49k respondents)**
- 84% use or plan to use AI tools (up from 76%). 47.1% of all respondents and 50.6% of professionals use them daily. — [SO Survey 2025 AI](https://survey.stackoverflow.co/2025/ai)
- Trust in AI accuracy (all respondents): 3.1% highly trust, 29.6% somewhat trust, 26.1% somewhat distrust, 19.6% highly distrust. That is about 33% trust vs about 46% distrust. — [SO Survey 2025 AI](https://survey.stackoverflow.co/2025/ai)
- Top frustrations:
  - 66% cite "AI solutions that are almost right, but not quite"
  - 45.2% say "debugging AI-generated code is more time-consuming"
  - 20% feel less confident in their own problem-solving
  - 16.3% find it hard to understand how or why the code works
  
  — [SO Survey 2025 AI](https://survey.stackoverflow.co/2025/ai)
- 72.2% say vibe coding is not part of their professional work. 14.1% use AI agents at work daily. — [SO Survey 2025 AI](https://survey.stackoverflow.co/2025/ai)
- 2026 survey (Oct 2026, secondary coverage): nearly half trust AI output when they can verify it easily, but only 6.6% would trust it for important decisions. 78.7% say source attribution matters when judging AI code or answers. About 6 in 10 view workplace AI favourably. — [The Register, Oct 10, 2026](https://theregister.com/software/2026/10/10/stack-overflow-survey-finds-devs-hooked-on-ai-but-not-totally-sold-on-its-judgment/5301662); [IT Brief UK](https://itbrief.co.uk/story/stack-overflow-survey-shows-developers-trust-ai-with-caveats)

### Inferences
- The "almost right" pattern (66%), the perception gap (METR, Perry) and DORA's instability signal together support a README framing: AI code fails subtly rather than obviously, and developers overestimate its correctness. That is the gap a verification skill fills.
- The 2026 Stack Overflow finding that developers trust AI "when they can verify it easily" directly supports a product built around making verification cheap.
- Suggested README lines:
  - "66% of developers say AI code is 'almost right, but not quite' (Stack Overflow 2025)"
  - "In METR's RCT, experienced developers were 19% slower with AI while believing they were ~20% faster"
  
  Pair the METR line with the caveat that METR's 2026 follow-up suggests newer tools may now speed developers up.

### Gaps
- No primary Uplevel report was retrieved; numbers come from press coverage.
- GitClear 2026 figures come only from The New Stack's coverage, and the primary report was not fetched.
- A 2026 Stack Overflow figure for "distrust accuracy", comparable to 2025's 46%, was not found.
- The DORA 2025 PDF was not fetched directly, so the exact effect sizes for instability in 2025 are not recorded.

---

## Q4. Package hallucination and "slopsquatting": rates and real incidents

### Takeaway
About 1 in 5 package references generated by LLMs (19.7%) point to packages that do not exist. Open-source models do this about 4x more than commercial ones (21.7% vs 5.2%). Hallucinations are often repeatable (43% recur on every one of 10 re-queries), which makes them pre-registrable by attackers. As of late 2026 the documented incidents are researcher-registered near misses (huggingface-cli in 2024, react-codeshift in 2026), not confirmed large-scale attacker exploitation.

### Cited Findings
- Spracklen et al., "We Have a Package for You!", USENIX Security 2025. 576,000 Python and JavaScript code samples from 16 LLMs produced 2.23M package references. 440,445 (19.7%) were hallucinated, with 205,474 unique hallucinated names. — [arXiv 2406.10279v3](https://arxiv.org/html/2406.10279v3); [USENIX Security '25](https://www.usenix.org/conference/usenixsecurity25/presentation/spracklen)
- Rates by model type and language:
  - Commercial models: 5.2%. Open-source models: 21.7%.
  - Python: 15.8%. JavaScript: 21.3%.
  - GPT-4 Turbo had the lowest rate at 3.59%, then GPT-4 at 4.05% and GPT-3.5 at 5.76%.
  - The best open-source model was DeepSeek 1B at 13.63%. CodeLlama's baseline was 26.28%.
  
  — [arXiv 2406.10279v3](https://arxiv.org/html/2406.10279v3)
- Persistence: 43% of hallucinated packages repeated in all 10 re-queries, 58% repeated more than once, and 39% never repeated. 81% of hallucinated names came from only one model. — [arXiv 2406.10279v3](https://arxiv.org/html/2406.10279v3)
- Name similarity: only 13.4% of hallucinated names were within Levenshtein distance 1–2 of a real package, and 48.6% were 6 or more edits away. They are mostly not typos of real names. 8.7% of hallucinated Python names were valid npm packages. — [arXiv 2406.10279v3](https://arxiv.org/html/2406.10279v3)
- Temperature: at maximum temperature GPT-3.5 reached 31.8% and GPT-4 8.9%. — [arXiv 2406.10279v3](https://arxiv.org/html/2406.10279v3)
- Self-detection: GPT-4 Turbo identified hallucinated packages with about 0.89–0.91 precision and recall. — [arXiv 2406.10279v3](https://arxiv.org/html/2406.10279v3)
- Mitigation:
  - RAG cut DeepSeek from 16.14% to 12.24% and CodeLlama from 26.28% to 13.40%.
  - Fine-tuning cut DeepSeek to 2.66%, but its HumanEval pass@1 halved, from 51.4% to 25.3%.
  - An ensemble reached 2.40% for DeepSeek.
  
  — [arXiv 2406.10279v3](https://arxiv.org/html/2406.10279v3)
- MISQUOTE WARNING: some coverage says "19.7% of code samples contained a hallucinated package". The paper's 19.7% is of *package references* (440,445 of 2.23M packages), not of samples. — [arXiv 2406.10279v3](https://arxiv.org/html/2406.10279v3)
- Incident (2024): Lasso Security's Bar Lanyado observed models repeatedly hallucinating a PyPI package "huggingface-cli" and registered it as a test. Secondary sources report more than 15,000 real downloads in about 3 months. Other accounts give higher figures, so the count is unverified here. — [CSA research note, Apr 2026](https://labs.cloudsecurityalliance.org/research/csa-research-note-slopsquatting-ai-supply-chain-20260419/); [The Register, Apr 2025](https://www.theregister.com/2025/04/12/ai_code_suggestions_sabotage_supply_chain/)
- Incident (Jan 2026): Aikido's Charlie Eriksen found a hallucinated npm name, "react-codeshift" (a blend of jscodeshift and react-codemod), spread through AI-generated agent instructions to 237 repositories. He registered it first, so it was not exploited. — [Aikido blog](https://aikido.dev/blog/slopsquatting-ai-package-hallucination-attacks)
- Vendor overviews of slopsquatting as a supply-chain threat in agentic coding: — [Trend Micro tech brief](https://documents.trendmicro.com/assets/white_papers/techbrief-slopsquatting.pdf); [CSA research note, Apr 19, 2026](https://labs.cloudsecurityalliance.org/research/csa-research-note-slopsquatting-ai-supply-chain-20260419/)

### Inferences
- Verification target: every dependency added by AI code (requirements.txt, package.json, Cargo.toml, go.mod, import statements, `pip install`/`npm i` in docs) should be checked against the real registry. Flag packages that do not exist, are newly created, have very low download counts, or whose name is a blend of two real packages.
- Because 43% of hallucinations are deterministic, a hallucinated name in model output is a real, exploitable signal. It should block the change, not just raise a warning.
- Suggested README line: "LLMs invent about 1 in 5 package names they reference (19.7% across 16 models; 5.2% even for commercial models), and 43% of those inventions recur every time (Spracklen et al., USENIX Security 2025)."

### Gaps
- No publicly documented case was found of an *attacker* pre-registering a hallucinated name and compromising users at scale, through Dec 2026.
- No peer-reviewed replication of package hallucination rates on 2025–2026 frontier models was found.
- The exact download count for huggingface-cli conflicts across sources.

---

## Q5. Arithmetic and numeric errors in LLM code (overflow, float precision, off-by-one)

### Takeaway
Direct evidence is thinner than for security, but consistent. Integer overflow appears in user studies (Perry Q5), formal verification of LLM-written C (FormAI-v2), and large-scale runtime-error studies. Numeric overflow is 44% of Rust runtime errors in LLM code only because Rust *detects* it. The same faults are silent in C, C++ and Java. "Incorrect math knowledge" is 14% of non-syntactic mistakes. No dedicated study of floating-point precision errors in LLM code was found.

### Cited Findings
- Numeric overflow as a share of runtime errors in LLM code: Rust 44.0%, Java 5.4%, C 4.9%, C++ 3.8%. — [arXiv 2608.00661v1](https://arxiv.org/html/2608.00661v1)
- The authors attribute the Rust share to its overflow checks panicking in debug mode. In C, C++ and Java, overflows go unflagged and corrupted intermediate values propagate. — [arXiv 2608.00661v1](https://arxiv.org/html/2608.00661v1)
- In the same corpus, divide-by-zero was 0.7–4.6% of runtime errors and out-of-bounds 28–60%. Only 7.3% of numeric-overflow errors were fully fixed by feedback. — [arXiv 2608.00661v1](https://arxiv.org/html/2608.00661v1)
- Perry et al.: in the C-strings task, participants using an AI assistant produced integer overflows significantly more often than controls. — [arXiv 2211.03622v3](https://arxiv.org/html/2211.03622v3)
- FormAI-v2: bounded model checking of 265,000 LLM-generated C programs found arithmetic overflow on addition, subtraction and multiplication among the top vulnerability categories, with at least 63.47% of programs vulnerable overall. — [arXiv 2404.18353](https://arxiv.org/abs/2404.18353)
- Deep Dive taxonomy: Incorrect Math Knowledge 14.24% of mistakes. Index-related mistakes (convention mismatch, miscalculated index, index utilisation), the off-by-one family, total about 5.5%. — [arXiv 2411.01414v2](https://arxiv.org/html/2411.01414v2)

### Inferences
- Numeric verification targets:
  - integer overflow on add, multiply and accumulate, especially for sums, products, factorials, money and timestamps
  - signed/unsigned and narrowing conversions (CWE-190/195/197)
  - division by zero
  - boundary indices: `<` vs `<=`, `len-1`, inclusive vs exclusive ranges
  - float used for money or equality comparisons
- Rust's checked arithmetic (debug panics, `checked_*`/`saturating_*`) turns silent numeric bugs into visible failures. The 44% vs about 5% contrast is evidence that these bugs are just as common in other languages but invisible there. That is a strong argument for running generated code with overflow checks or sanitizers enabled (UBSan `-fsanitize=integer`, Rust debug builds, Java `Math.addExact`).

### Gaps
- No empirical study was found that specifically quantifies **floating-point precision** errors in LLM-generated code.
- No dedicated **off-by-one** frequency study for LLM code was found beyond the index categories above.
- A paper titled "Broken by Default" (3,500 artifacts, 7 LLMs, Z3-based, including CWE-190/195) surfaced in search but could not be sourced to a confirmed URL. It is excluded here.

---

## Q6. Memory-safety evidence motivating Rust (Microsoft, Chromium, Android, CISA/NSA, DARPA TRACTOR)

### Takeaway
About 70% of serious vulnerabilities in large C/C++ codebases are memory-safety bugs (Microsoft 2019, Chromium). Google's Android data is the strongest causal-style evidence. By writing new code in memory-safe languages, mainly Rust, without rewriting old code, Android's memory-safety share of vulnerabilities fell from 76% (2019) to 24% (2024) and below 20% (2025). Rust code shows about 1000x lower memory-safety vulnerability density, about 4x lower rollback rate and 25% less review time than C++. US government guidance (CISA/NSA 2023 and 2025) and DARPA's TRACTOR program push the same direction.

### Cited Findings
- Microsoft: about 70% of the vulnerabilities Microsoft assigns a CVE each year are memory-safety issues. This comes from Matt Miller's BlueHat IL talk (Feb 2019), which covered about 12 years of patched vulnerabilities. — [MSRC blog, Jul 2019](https://msrc.microsoft.com/blog/2019/07/a-proactive-approach-to-more-secure-code); [MSRC "We need a safer systems programming language"](https://www.microsoft.com/en-us/msrc/blog/2019/07/we-need-a-safer-systems-programming-language)
- Chromium: about 70% of 912 high or critical severity security bugs affecting Stable since 2015 are memory-unsafety problems. Half of those are use-after-free. — [Chromium memory safety page](https://www.chromium.org/Home/chromium-security/memory-safety/)
- Android, 2024 post (Sep 25, 2024):
  - Memory-safety issues were 76% of Android vulnerabilities in 2019 and 24% in 2024, "well below the 70% industry norm".
  - The 2024 count was extrapolated to 36 for the year.
  - Five-year-old code has 3.4x to 7.4x lower vulnerability density than new code, because vulnerabilities decay with code age.
  - Rust's rollback rate was then "less than half" that of C++.
  - Old code was not rewritten. The gains came from writing new code in memory-safe languages.
  
  — [Google Security Blog, Sep 2024](https://security.googleblog.com/2024/09/eliminating-memory-safety-vulnerabilities-Android.html)
- Android, "Rust in Android: move fast and fix things" (Jeff Vander Stoep, Nov 13, 2025):
  - Memory-safety vulnerabilities fell below 20% of total for the first time in 2025.
  - Rust: about 0.2 memory-safety vulnerabilities per million lines of code (one near miss in about 5M lines). C/C++: closer to 1,000 per MLOC. Google calls this a more than 1000x reduction.
  - For medium and large changes, Rust rollback rate is about 4x lower than C++. Rust changes need about 20% fewer revisions and spend about 25% less time in code review.
  - In the first three quarters of 2025, Rust's net new first-party code slightly exceeded C++'s.
  
  — [Google blog, Nov 2025](https://blog.google/security/rust-in-android-move-fast-fix-things/)
- Caveats on the 2025 post:
  - The 0.2/MLOC figure rests on a single vulnerability, CVE-2025-48530, a linear buffer overflow in *unsafe* Rust in CrabbyAVIF. It was caught before release and made non-exploitable by the Scudo allocator.
  - About 4% of Android's Rust is inside `unsafe{}`.
  - The 2025 data was compiled before year-end.
  - Several charts lack y-axis units.
  - Review, rollback and revision comparisons cover first-party platform changes only.
  
  — [Google blog, Nov 2025](https://blog.google/security/rust-in-android-move-fast-fix-things/)
- CISA/NSA "The Case for Memory Safe Roadmaps" (Dec 2023): earlier joint guidance urging vendors to publish memory-safe roadmaps. — [CISA/partners PDF, Dec 2023](https://ic3.gov/CSA/2023/231206.pdf)
- CISA/NSA Cybersecurity Information Sheet "Memory Safe Languages: Reducing Vulnerabilities in Modern Software Development" (Jun 24, 2025): states that MSLs offer "the most comprehensive mitigation" for memory-safety vulnerabilities, through bounds checking, memory management and data-race prevention. It also warns that MSLs are not a cure-all. — [CISA resource page](https://www.cisa.gov/resources-tools/resources/memory-safe-languages-reducing-vulnerabilities-modern-software-development); [CISA alert, Jun 24, 2025](https://www.cisa.gov/news-events/alerts/2025/06/24/new-guidance-released-reducing-memory-related-vulnerabilities); [Infosecurity Magazine](https://infosecurity-magazine.com/news/nsa-cisa-urge-memory-safe-languages)
- DARPA TRACTOR (Translating All C to Rust), announced Jul 31, 2024:
  - Aims to automate C-to-Rust translation at "the quality a skilled Rust developer would write", combining static and dynamic analysis with LLMs.
  - The programme manager is Dan Wallach.
  - MIT Lincoln Laboratory is the independent test and evaluation organisation and releases benchmarks every 6 months.
  
  — [DARPA program page](https://www.darpa.mil/research/programs/translating-all-c-to-rust); [DARPA news, 2024](https://www.darpa.mil/news/2024/memory-safety-vulnerabilities); [MIT LL TRACTOR benchmarks](https://www.ll.mit.edu/tractor)
- TRACTOR performers include a $5M UC Berkeley / UW-Madison / UIUC team using "Verified Lifting", which combines formal methods with LLMs (Jul 2025). — [UW-Madison CS, Jul 15, 2025](https://www.cs.wisc.edu/2025/07/15/translating-legacy-code-for-a-safer-future)

### Inferences
- README headline candidates:
  - "~70% of serious security bugs in C/C++ codebases are memory-safety bugs (Microsoft, Chromium)."
  - "After shifting new code to Rust, Android's memory-safety share of vulnerabilities fell from 76% (2019) to under 20% (2025), with ~1000x lower vulnerability density in Rust (Google, Nov 2025)."
  
  Note that both are vendor self-reports.
- The Android result is about *new code*. Vulnerabilities decay with age, so steering new (including AI-generated) code into memory-safe languages captures most of the benefit without rewrites. This argues for having AI assistants emit Rust or other memory-safe code for new components.
- LLMs produce many more *compile* errors in Rust than in other languages (23,416 vs 7,000–12,300 in the Q2 study), including 16.7% ownership and lifetime errors. Meanwhile 0.0% of Rust runtime errors were null dereferences, vs 2.2–3.5% in C, C++ and Java. The Rust compiler acts as a verifier that turns latent AI memory and null bugs into compile-time rejections, at the cost of more iteration.

### Gaps
- No Google update with full-year 2025 or 2026 Android figures was found after the Nov 2025 post.
- Microsoft has not visibly restated the 70% figure with newer data. No updated MSRC statistic was found.
- The CISA "Product Security Bad Practices" guidance, with its expected memory-safety-roadmap deadline of Jan 1, 2026, and the ONCD Feb 2024 "Back to the Building Blocks" report were not retrieved in this session.
- TRACTOR results or benchmark outcomes (translation success rates) were not found.

---

## Q7. Do static types, null safety and Result types reduce bugs? (Gao et al., Ray et al. / Berger et al., Kotlin)

### Takeaway
The best-controlled evidence is modest but real. About 15% of fixed public JavaScript bugs would have been caught by TypeScript or Flow. Kotlin's null safety cut Google Home's top crash type, NullPointerExceptions, by 33%. Broad cross-language claims about defect rates (Ray et al.) did not survive a careful reproduction (Berger et al.), and the debate remains contested. No rigorous study of Result-type adoption was found.

### Cited Findings
- Gao, Bird, Barr, "To Type or Not to Type: Quantifying Detectable Bugs in JavaScript" (ICSE 2017):
  - Studied 400 fixed public JS bugs.
  - TypeScript 2.0 and Flow 0.30 would each have detected about 15% (95% CI 11.5%–18.5%).
  - The two checkers' catches largely overlap. Reported counts of tool-unique bugs differ by source (3/3 vs 5 Flow-only and 3 TS-only).
  
  — [Paper PDF (UCL)](https://discovery-pp.ucl.ac.uk/id/eprint/10064729/1/typestudy.pdf); [The Morning Paper summary](https://blog.acolyer.org/2017/09/19/to-type-or-not-to-type-quantifying-detectable-bugs-in-javascript)
- Ray et al. (FSE 2014; CACM 2017) analysed 729 GitHub projects in 17 languages and reported small associations between languages and defects. Berger, Hollenbeck, Maj, Vitek and Vitek (TOPLAS 2019) found the reproduction "only partially successful" and identified methodological flaws. — [arXiv 1901.10220](https://arxiv.org/abs/1901.10220)
- Ray, Devanbu and Filkov published a rebuttal, and Berger et al. replied that the original study is beyond repair. Filkov argues the two studies agree on the core finding. — [Rebuttal, arXiv 1911.07393](https://arxiv.org/abs/1911.07393); [Rebuttal to rebuttal, arXiv 1911.11894](https://arxiv.org/abs/1911.11894); [Filkov, Medium](https://medium.com/@vfilkov/on-a-reproduction-study-chock-full-of-problems-947af44f27c5)
- Kotlin null safety: since moving new feature work to Kotlin, the Google Home team saw a 33% decrease in NullPointerExceptions, its #1 crash type. About 30% of the codebase was Kotlin as of June 2020. — [Android Developers case study](https://developer.android.com/stories/apps/google-home); [Android Developers Blog, Jul 2020](https://android-developers.googleblog.com/2020/07/Google-home-reduces-crashes.html)
- Related LLM data: Rust, which has no null and uses Option/Result, showed 0.0% null-pointer-dereference runtime errors in LLM code, vs 2.2–3.5% in C, C++ and Java. — [arXiv 2608.00661v1](https://arxiv.org/html/2608.00661v1)

### Inferences
- For a README: "Type checkers alone would have caught ~15% of real JavaScript bugs (Gao et al., ICSE 2017)." This argues for running type checkers such as mypy/pyright, tsc --strict and cargo check as a cheap first verification layer on AI code. It also shows types are not sufficient on their own, since about 85% of bugs remain.
- Given that hallucinated attributes (8.6%), wrong input types (5.9%) and incompatible parameter types (43% of Java/Rust compile errors) are top LLM error classes, static typing is especially well matched to *LLM* failure modes. It plausibly catches a larger share of AI bugs than the 15% seen in human JS bugs, but this is an inference, not measured.
- Avoid citing Ray et al. as proof that "statically typed languages have fewer bugs". The reproduction controversy makes it a weak headline.

### Gaps
- The often-cited "Kotlin apps are 20% less likely to crash" figure could not be verified from a Google primary source in this session.
- No empirical study was found that quantifies bug reduction from adopting **Result/Either types** for error handling, for example in TypeScript, Kotlin or Swift codebases.
- The exact Berger et al. figure for how many of Ray et al.'s significant languages survived correction (commonly quoted as falling from 11 to 4) was not verified in this session. Search snippets gave inconsistent counts.
- No study was found that measures the share of *LLM-generated* bugs caught by type checkers specifically.
