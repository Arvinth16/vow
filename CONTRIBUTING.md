# Contributing to Vow

Bug reports are the most valuable contribution, especially a program that makes the prover say `proved`
for something that is false. Open an issue with the `.vow` file and the receipt.

Working on the toolchain:

```bash
uv venv && uv pip install -e ".[dev]"
python -m pytest -q                       # all tests must pass
python scripts/check_examples.py          # examples keep their documented verdicts
python scripts/rebuild_bench.py --check   # every benchmark solution still passes its hidden tests
```

Rules (also in `AGENTS.md`):

- The prover must stay sound. Anything it can't model raises `Unsupported` (the obligation becomes
  `unproved`), never a guess. A soundness fix comes with a regression test in `tests/`.
- Every diagnostic has a stable code in `src/vow/diagnostics.py` and a concrete `fix`.
- Never weaken a test or a contract to make a change pass.
- Keep files under 500 lines where you can.

Good first issues: new builtins with prover support, better error messages, `vow port` generators for more
Python types, and new benchmark tasks that separate agents with and without contracts.
