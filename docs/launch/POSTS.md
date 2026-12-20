# Launch posts (drafts)

Drafts for you to post yourself. Each one leads with something concrete and states the honest benchmark
result, which is what tends to survive Hacker News and Reddit comments. Post the Show HN on a weekday
morning US Eastern time, and be around for the first two hours to answer questions.

---

## Show HN

**Title:** Show HN: Vow – a contract-first language for AI agents, checked by z3 and mutation testing

**Text:**

I built Vow because "the agent says it's done" isn't evidence. Every Vow function states `requires`,
`ensures` and `example`s, and `vow verify` then:

- proves what it can with z3 (index bounds, division, refinements, loop invariants, termination), and re-runs
  every counterexample through the compiled code before calling it a bug;
- turns each contract into Hypothesis property tests;
- plants bugs in each function body (mutation audit) and lists the ones your contract still accepts, which
  is how you find weak specs;
- with `vow lock`, fails if a later edit weakens a contract, the classic way an agent "fixes" a test.

It compiles to plain Python, has generics, closures and modules, and ships as a Claude Code plugin and Agent
Skill. `vow port` does the test and audit half for Python you already have, via a `@contract` decorator.

The honest part: I benchmarked it twice. On 25 function-sized tasks and on 4 multi-step maintenance tasks
(24 agent runs), Claude Haiku and Sonnet wrote fully correct code with and without Vow. Current models are
at the ceiling on precisely specified work this size. What Vow changes is the evidence you get (proofs,
property tests, mutation scores) and the cheating it blocks. The benchmarks and a red-team pass found 20 bugs
in Vow itself, including two false proofs from z3 string escapes, all fixed and written up in the README.

Inspired by Anthropic's Rattle, which verifies down to machine code; Vow is the lightweight version that
runs anywhere Python does. Apache-2.0. Feedback very welcome, especially programs that break the prover.

https://github.com/Arvinth16/vow

---

## r/ClaudeAI / r/LocalLLaMA

**Title:** I made Claude prove its code instead of saying "done": Vow, a contract-first language + Claude Code plugin

**Body:** (use the Show HN text, plus)

Install in Claude Code:

    /plugin marketplace add Arvinth16/vow
    /plugin install vow@vow

The plugin's Stop hook won't let the agent finish while a changed `.vow` file (or a Python file with
`@contract`s) fails verification, and the skill forbids weakening contracts or deleting lock files.

---

## r/programming

**Title:** Vow: contracts as syntax, z3 proofs, and mutation testing that tells you when your spec is too weak

Lead with the `clamp` example: the contract `lo <= result <= hi` passes every generated test, yet the
mutation audit shows it also accepts a clamp that returns `lo` for every in-range input. Then link the repo.

---

## X / Bluesky thread

1. AI agents say "done". I wanted proof. Vow is a small contract-first language: every function states what
   it promises, z3 proves what it can, property tests and planted bugs check the rest. Compiles to Python.
   [demo.svg as a GIF or screenshot]
2. The part I like most: mutation audit. Vow breaks your function on purpose. If your contract still
   passes, it shows you the exact bug your spec would let through.
3. `vow lock` stops the classic agent move of weakening a test to make it pass. Weaken a locked contract
   and verification fails, with an input showing what the weaker contract now allows.
4. Honest results: on 25 new-code tasks and 24 maintenance runs, Claude was already correct with or without
   Vow. What changes is the evidence. Benchmarks and a red team found 20 bugs in Vow itself, all fixed and public.
5. Claude Code plugin + Agent Skill, `vow port` for existing Python, Apache-2.0:
   https://github.com/Arvinth16/vow

---

## Before posting

- Publish to PyPI first (see `docs/launch/RELEASE.md`) so `pip install vow-lang` works.
- Set the repository's social preview image (Settings → General → Social preview); a screenshot of
  `docs/assets/demo.svg` at 1280×640 works.
- Pin the repo on your GitHub profile.
