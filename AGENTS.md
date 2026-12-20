# Working with this repository

This repo is **Vow**, a contract-first programming language for AI agents, plus a verification skill.

| To | Read |
|---|---|
| Write or verify code with Vow (in any project) | [skills/vow/SKILL.md](skills/vow/SKILL.md), then [skills/vow/references/language.md](skills/vow/references/language.md) |
| Apply the same discipline in another language | [skills/vow/references/other-languages.md](skills/vow/references/other-languages.md) |
| Change the Vow toolchain itself | `src/vow/` (parser, checker, prover, codegen, property tests, audit). Run `python -m pytest` after every change; all tests must pass. |

Rules when working on Vow itself:

- Keep files under 500 lines. Every diagnostic needs a stable code in `src/vow/diagnostics.py` and a concrete `fix`.
- The prover must stay sound: anything it can't model raises `Unsupported` (the obligation becomes "unproved"), never a guess.
- Never weaken a test or a contract to make a change pass.
