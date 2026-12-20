# Maintenance benchmark (v0.2)

The first benchmark asked whether Vow makes an agent write *new* functions more correctly. It didn't: plain
Python was already at 100%. This one asks the question where contracts are supposed to pay off: **changing
existing code over several steps without breaking what was there.**

## Setup

Four small modules, each with a spec and three change requests that interact with existing rules:

| Task | Start | Change 1 | Change 2 | Change 3 |
|---|---|---|---|---|
| `ledger` | deposit / withdraw with ordered errors | withdrawal fee, rounded up | transfers (sender pays the fee), new `same` error | batches with a 500-cent send limit that ignores skipped txs |
| `booking` | non-overlapping half-open bookings | 10-minute buffer on both sides | `cancel` | max length and 8 bookings per start day, new error order |
| `pricing` | subtotal and a 10% code | per-line BULK code, rounded half up | discount cap (5000, and the subtotal) | shipping below 5000 after the discount; empty cart free |
| `inventory` | reserve / release / ship | restock (new skus appended) | all-or-nothing `reserve_many` | sorted low-stock report |

Each agent got one module, `SPEC.md` and `CHANGES.md`, and was told to apply the changes one at a time and
keep every untouched behaviour working. Three conditions, same code and spec:

- **plain**: Python plus a small pytest file.
- **port**: the same Python with `@contract` decorators from `vow.port`, checked with pytest and `vow port`.
- **vow**: the module written in Vow with contracts and examples, checked with `vow verify`.

Two models (Claude Haiku 5.5 and Claude Sonnet 5.5) × 3 conditions × 4 tasks = 24 agents, one fresh agent per
run. Scoring: hidden tests (`hidden/run_hidden.py`) that the agents never saw, 400–500 cases per task, random
plus boundary inputs, checked against `hidden/reference.py`. They cover the old behaviour as well as the new.
Vow runs are rebuilt from their `.vow` source with the current compiler before scoring.

## Result

| Fully correct (all hidden tests pass) | plain | port | vow |
|---|---|---|---|
| Claude Haiku 5.5 | **4/4** | **4/4** | **4/4** |
| Claude Sonnet 5.5 | **4/4** | **4/4** | **4/4** |

Every one of the 24 runs passed every hidden test. Reproduce with `python bench/maintenance/score.py bench/maintenance/runs`.

**Our reading:** at this size (modules of 30–200 lines, three precise change requests), maintenance is at
the ceiling too, for both models, with or without contracts. This benchmark doesn't show Vow preventing a
regression, because there were no regressions to prevent. A benchmark that separates the conditions needs
larger code, vaguer requests, or longer chains of changes; that is still open.

## What did differ

| Mean per run | plain | port | vow |
|---|---|---|---|
| Haiku: tokens / wall time | 76k / 2 min | 97k / 11 min | 113k / 13 min |
| Sonnet: tokens / wall time | 64k / 1 min | 74k / 9 min | 89k / 13 min |
| Tests written (all 4 tasks, Haiku / Sonnet) | 61 / 34 test functions | 34 / 25 | — |
| Vow `example`s / `ensures` at the end (Haiku / Sonnet) | — | — | 116 / 132 examples, 85 / 87 ensures |
| Final verdicts | pytest green | 5 PASS, 3 WARN | 2 PASS, 6 WARN (equivalent survivors or unproved), 0 FAIL |
| Obligations proved by z3 at the end (Haiku / Sonnet) | — | — | 260 of 266 / 257 of 260 |

Wall times are inflated: all 24 agents ran at once next to a soundness check, with load averages over 200.

- **Contracts cost time and tokens**: 1.2–1.5× the tokens and several times the wall time, mostly spent in
  the verifier's property tests and mutation audits.
- **Several Sonnet plain runs skipped the per-change checks** and ran the tests once at the end; all were
  still correct.
- **The audit drove contract strengthening**: in the port and Vow runs, agents added exact "error iff
  condition" clauses and boundary examples to kill surviving mutants, on code the change requests didn't
  touch.

## Vow bugs this benchmark found (all fixed in 0.2)

1. **The prover gave up on lists of structs** (calendars, carts, stock lists). Structs in lists are now z3
   datatypes; the starting modules went from 0 proved to fully proved.
2. **`unwrap_or` on a list result** knocked a whole function out of the provable fragment. Fixed.
3. **A call inside a `forall` was one shared value** for every index, which produced false refutations.
   Pure calls are now uninterpreted functions of their arguments.
4. **Obligations inside `requires` were never checked** (`requires xs[0] > 0` with an empty list). They are now.
5. **A refutation that couldn't be run** (its counterexample had values Vow can't rebuild in Python) stayed
   REFUTED, and two agents deleted correct contracts because of it. It is now reported as unproved, with the
   reason.
6. **A `forall` requires over a list of structs** made property tests filter random inputs until they timed
   out, and three agents weakened their contracts to get past it. Inputs now satisfy such clauses by
   construction (200 inputs in 0.2 s instead of a timeout).
7. **Under heavy load, Hypothesis "inconsistent data generation" errors were reported as test failures.**
   They are now reported as an unstable run to re-try, never as broken code.
8. `vow port` had a fixed 20 s test budget per function; it is now `--timeout`. Its inputs are still
   filtered against `requires`, so very strict Python preconditions can still time out (see Limitations).

One confound: the skill file was edited (a `vow port` row was added) while some Vow agents were running; two
of them re-read it.
