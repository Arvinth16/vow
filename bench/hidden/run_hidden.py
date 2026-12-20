"""Score a solution file against the hidden tests: python run_hidden.py TASK SOLUTION.py"""
from __future__ import annotations

import copy
import importlib.util
import json
import random
import signal
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from reference import TASKS  # noqa: E402

N_RANDOM = 400


def norm(v):
    name = type(v).__name__
    if name == "Some":
        return norm(v.value)
    if name in ("_Nothing", "NoneType"):
        return None
    if name in ("Ok",):
        return norm(v.value)
    if isinstance(v, bool):
        return v
    if isinstance(v, (list, tuple)):
        return [norm(x) for x in v]
    return v


class Timeout(Exception):
    pass


def _alarm(*_):
    raise Timeout()


def score(task: str, solution: Path) -> dict:
    ref, gen, edges = TASKS[task]
    spec = importlib.util.spec_from_file_location(f"sol_{task}", solution)
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    try:
        spec.loader.exec_module(mod)  # type: ignore[union-attr]
        fn = getattr(mod, task)
    except Exception as e:  # noqa: BLE001
        return {"task": task, "passed": 0, "total": 1, "error": f"import failed: {e}"}
    rnd = random.Random(20261220)
    cases = list(edges) + [gen(rnd) for _ in range(N_RANDOM)]
    passed, failures = 0, []
    signal.signal(signal.SIGALRM, _alarm)
    for args in cases:
        want = ref(*copy.deepcopy(args))
        signal.setitimer(signal.ITIMER_REAL, 2.0)
        try:
            got = norm(fn(*copy.deepcopy(args)))
        except BaseException as e:  # noqa: BLE001
            got = f"<raised {type(e).__name__}: {str(e)[:80]}>"
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        if got == want:
            passed += 1
        elif len(failures) < 5:
            failures.append({"args": repr(args), "want": repr(want), "got": repr(got)})
    return {"task": task, "passed": passed, "total": len(cases), "failures": failures}


if __name__ == "__main__":
    print(json.dumps(score(sys.argv[1], Path(sys.argv[2])), indent=2))
