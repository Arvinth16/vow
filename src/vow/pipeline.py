"""Front-to-back pipeline: source -> AST -> checked program -> Python module object."""
from __future__ import annotations

import itertools
import sys
import types
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from . import syntax as A
from .checker import CheckResult, check
from .codegen_py import generate
from .diagnostics import Diagnostic, VowError
from .parser import parse

_counter = itertools.count()


@dataclass
class Compiled:
    result: Optional[CheckResult]
    diags: list[Diagnostic]
    python: str = ""

    @property
    def ok(self) -> bool:
        return self.result is not None and not any(d.severity == "error" for d in self.diags)


sys.setrecursionlimit(max(sys.getrecursionlimit(), 4000))


def _too_deep(what: str) -> Diagnostic:
    return Diagnostic("V017", "error", f"code is nested too deeply ({what})", 1, 1,
                      "split deeply nested expressions into `let` bindings or helper functions")


def parse_program(src: str, path: str = "<input>") -> tuple[Optional[A.Program], list[Diagnostic]]:
    """Parse a file and bring in the modules it `use`s. Errors come back as diagnostics."""
    try:
        prog = parse(src, path)
    except VowError as e:
        return None, [e.diag]
    except RecursionError:
        return None, [_too_deep("parser recursion limit")]
    from .modules import resolve_uses
    base = Path(path).resolve().parent if path != "<input>" else Path.cwd()
    diags = resolve_uses(prog, base, [Path(path).resolve()] if path != "<input>" else [])
    return (None if diags else prog), diags


def compile_source(src: str, path: str = "<input>") -> Compiled:
    prog, diags = parse_program(src, path)
    if prog is None:
        return Compiled(None, diags)
    return compile_program(prog)


def compile_program(prog: A.Program) -> Compiled:
    try:
        r = check(prog)
        c = Compiled(r, list(r.diags))
        if c.ok:
            c.python = generate(r)
            compile(c.python, "<vow>", "exec")
    except RecursionError:
        return Compiled(None, [_too_deep("checker recursion limit")])
    except (SyntaxError, MemoryError) as e:
        msg = getattr(e, "msg", str(e))
        if "nest" in msg or "too many" in msg or isinstance(e, MemoryError):
            return Compiled(None, [_too_deep(f"Python rejects the generated code: {msg}")])
        return Compiled(None, [Diagnostic("V017", "error", f"internal compiler error: generated Python is "
                                          f"invalid ({msg}); please report this program", 1, 1)])
    return c


def compile_file(path: str | Path) -> Compiled:
    p = Path(path)
    return compile_source(p.read_text(encoding="utf-8"), str(p))


def load_module(python: str, name: Optional[str] = None) -> types.ModuleType:
    """Execute generated Python as a fresh module (registered so dataclasses resolve)."""
    name = name or f"vow_generated_{next(_counter)}"
    mod = types.ModuleType(name)
    mod.__file__ = f"<{name}>"
    sys.modules[name] = mod
    try:
        exec(compile(python, f"<{name}>", "exec"), mod.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return mod


def unload(mod: types.ModuleType) -> None:
    sys.modules.pop(mod.__name__, None)
