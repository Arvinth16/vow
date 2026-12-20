"""Score a maintenance-task solution against the reference: python run_hidden.py TASK SOLUTION.py

Prints JSON: {"task", "passed", "total", "failures": [first few]}. Inputs are built with the solution's own
classes (Tx, Booking, Line, Item, Req), so Python and Vow-built solutions are scored the same way.
"""
from __future__ import annotations

import dataclasses
import importlib.util
import json
import random
import signal
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import reference as R  # noqa: E402

SEED = 20261221


def norm(v):
    name = type(v).__name__
    if name == "Ok":
        return norm(v.value)
    if name == "Err":
        return "err:" + str(v.error)
    if name == "Some":
        return norm(v.value)
    if name in ("_Nothing", "NoneType"):
        return None
    if dataclasses.is_dataclass(v) and not isinstance(v, type):
        return [norm(getattr(v, f.name)) for f in dataclasses.fields(v)]
    if isinstance(v, (list, tuple)):
        return [norm(x) for x in v]
    return v


def mk(mod, cls, **kw):
    return getattr(mod, cls)(**kw)


# ---------------------------------------------------------------- scenario generators: (label, fn name, args)

def ledger_cases(rnd, mod):
    kinds = ["deposit", "withdraw", "withdraw", "transfer", "transfer", "transfer"]
    amounts = [-5, 0, 1, 2, 99, 100, 101, 150, 199, 200, 201, 250, 499, 500, 501, 700]
    def bal():
        return [rnd.choice([0, 1, 2, 100, 101, 102, 202, 300, 505, 506, 1000]) for _ in range(rnd.randint(1, 4))]
    out = []
    for _ in range(300):
        b = bal()
        k = rnd.choice(kinds + ["refund"] if rnd.random() < 0.1 else kinds)
        acct = lambda: rnd.randint(-1, len(b)) if rnd.random() < 0.15 else rnd.randrange(len(b))  # noqa: E731
        amt = rnd.choice(amounts) if rnd.random() < 0.3 else rnd.choice([1, 50, 99, 100, 101, 199, 200, 201, 300])
        args = (b, k, acct(), acct(), amt)
        out.append(("apply", args, args))
    for _ in range(200):
        b = bal()
        spec = [(rnd.choice(kinds), rnd.randrange(len(b)), rnd.randrange(len(b)),
                 rnd.choice([1, 50, 99, 100, 101, 150, 199, 200, 201, 250, 300, 0]))
                for _ in range(rnd.randint(0, 8))]
        mine = [mk(mod, "Tx", kind=k, src=s, dst=d, amount=a) for k, s, d, a in spec]
        ref = [R.Tx(k, s, d, a) for k, s, d, a in spec]
        out.append(("apply_all", (b, mine), (b, ref)))
    return out


def booking_cases(rnd, mod):
    out = []
    for _ in range(400):
        ref_cal = []
        day = rnd.choice([0, 1440, 2880])
        dense = rnd.random() < 0.3
        for j in range(rnd.randint(0, 12) if not dense else rnd.randint(6, 9)):
            s = day + (j * 30 if dense else rnd.randint(-20, 3000))
            r = R.book(ref_cal, s, s + (10 if dense else rnd.choice([1, 30, 50, 60, 1440, 1441])))
            if not isinstance(r, str):
                ref_cal = r
        mine = [mk(mod, "Booking", start=b.start, end=b.end) for b in ref_cal]
        if dense and rnd.random() < 0.6:
            s = day + rnd.choice([300, 330, 600, 1400])
        elif ref_cal and rnd.random() < 0.6:
            b = rnd.choice(ref_cal)
            s = rnd.choice([b.end + 9, b.end + 10, b.end + 11, b.start - 20, b.start - 21, b.end])
        else:
            s = day + rnd.randint(-30, 1500)
        e = s + rnd.choice([0, 1, 9, 10, 11, 30, 30, 60, 1440, 1441, -5])
        if rnd.random() < 0.25 and ref_cal:
            st = rnd.choice([rnd.choice(ref_cal).start, rnd.randint(0, 3000)])
            out.append(("cancel", (mine, st), (ref_cal, st)))
        else:
            out.append(("book", (mine, s, e), (ref_cal, s, e)))
    return out


def pricing_cases(rnd, mod):
    out = []
    for _ in range(500):
        spec = [(rnd.choice([-1, 0, 1, 5, 99, 250, 999, 1000, 2500, 40000]), rnd.choice([0, 1, 2, 9, 10, 11, 25]))
                for _ in range(rnd.randint(0, 5))]
        if rnd.random() < 0.7:
            spec = [(max(u, 0), max(q, 1)) for u, q in spec]
        code = rnd.choice(["", "TEN", "TEN", "BULK", "BULK", "BULK", "ten" if rnd.random() < 0.5 else "SAVE"])
        mine = [mk(mod, "Line", unit_cents=u, qty=q) for u, q in spec]
        out.append(("total", (mine, code), ([R.Line(u, q) for u, q in spec], code)))
    return out


def inventory_cases(rnd, mod):
    out = []
    skus = ["a", "b", "c", "d", "e"]
    for _ in range(500):
        spec = []
        for s in rnd.sample(skus, rnd.randint(0, 4)):
            q = rnd.randint(0, 12)
            spec.append((s, q, rnd.randint(0, q)))
        mine = [mk(mod, "Item", sku=s, qty=q, reserved=r) for s, q, r in spec]
        ref = [R.Item(s, q, r) for s, q, r in spec]
        op = rnd.choice(["reserve", "release", "ship", "restock", "reserve_many", "reserve_many", "low_stock"])
        have = [x[0] for x in spec]
        sku = rnd.choice(have) if have and rnd.random() < 0.8 else rnd.choice(skus + ["f"])
        n = rnd.choice([-1, 0]) if rnd.random() < 0.1 else rnd.choice([1, 1, 2, 3, 5, 8, 12])
        if op == "reserve_many":
            pool = have if have and rnd.random() < 0.8 else skus + ["f"]
            reqs = [(rnd.choice(pool), rnd.choice([-1, 1, 1, 2, 3, 5]) if rnd.random() < 0.1 else
                     rnd.choice([1, 1, 2, 3])) for _ in range(rnd.randint(0, 4))]
            out.append((op, (mine, [mk(mod, "Req", sku=s, n=k) for s, k in reqs]),
                        (ref, [R.Req(s, k) for s, k in reqs])))
        elif op == "low_stock":
            t = rnd.randint(0, 8)
            out.append((op, (mine, t), (ref, t)))
        else:
            out.append((op, (mine, sku, n), (ref, sku, n)))
    return out


TASKS = {
    "ledger": (ledger_cases, {"apply": R.apply, "apply_all": R.apply_all}),
    "booking": (booking_cases, {"book": R.book, "cancel": R.cancel}),
    "pricing": (pricing_cases, {"total": R.total}),
    "inventory": (inventory_cases, {n: getattr(R, n) for n in ("reserve", "release", "ship", "restock",
                                                              "reserve_many", "low_stock")}),
}


class Timeout(Exception):
    pass


def _alarm(*_):
    raise Timeout()


def score(task: str, solution: Path) -> dict:
    gen, refs = TASKS[task]
    spec = importlib.util.spec_from_file_location(f"maint_{task}", solution)
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    sys.modules[spec.name] = mod                 # type: ignore[union-attr]
    try:
        spec.loader.exec_module(mod)  # type: ignore[union-attr]
    except Exception as e:  # noqa: BLE001
        return {"task": task, "passed": 0, "total": 1, "error": f"import failed: {e}"}
    try:
        cases = gen(random.Random(SEED), mod)
    except Exception as e:  # noqa: BLE001
        return {"task": task, "passed": 0, "total": 1, "error": f"could not build inputs: {e}"}
    signal.signal(signal.SIGALRM, _alarm)
    passed, failures = 0, []
    for fname, mine, ref_args in cases:
        want = norm(refs[fname](*ref_args))
        signal.setitimer(signal.ITIMER_REAL, 2.0)
        try:
            fn = getattr(mod, fname)
            got = norm(fn(*mine))
        except BaseException as e:  # noqa: BLE001
            got = f"<raised {type(e).__name__}: {str(e)[:80]}>"
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        if got == want:
            passed += 1
        elif len(failures) < 5:
            failures.append({"call": fname, "args": repr(norm(list(ref_args)))[:200], "want": want, "got": got})
    return {"task": task, "passed": passed, "total": len(cases), "failures": failures}


if __name__ == "__main__":
    print(json.dumps(score(sys.argv[1], Path(sys.argv[2]))))
