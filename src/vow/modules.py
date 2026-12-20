"""`use` resolution (0.2): `use shapes::circle` brings every item of `shapes/circle.vow` (next to the file
that says `use`, or in a folder above it) into the program.

Imported functions are trusted by their contracts: `vow verify main.vow` proves, tests and audits only
main.vow's own functions, and calls into a module are checked against the module's `requires` and use its
`ensures`, the same way calls between functions in one file are. Verify each module file on its own.
"""
from __future__ import annotations

from pathlib import Path
from . import syntax as A
from .diagnostics import Diagnostic


def module_file(base: Path, path: list[str]) -> Path:
    """`use a::b` names a/b.vow, looked up next to the using file, then in each folder above it up to the
    project root (the first folder holding .git) so modules can name each other from the root.
    Module names are identifiers, so a path can't contain `..`, `/` or a drive."""
    rel = Path(*path[:-1], path[-1] + ".vow")
    d = base
    for _ in range(12):
        if (d / rel).is_file():
            return d / rel
        if (d / ".git").exists() or d.parent == d:
            break
        d = d.parent
    return base / rel


def resolve_uses(prog: A.Program, base: Path, stack: list[Path]) -> list[Diagnostic]:
    """Replace each `use` with the module's items (in place). `stack` holds the files being loaded, to
    report cycles. A module reached twice (directly and through another module) is included once."""
    from .pipeline import compile_program
    from .parser import parse
    from .diagnostics import VowError
    included: set[tuple[str, str]] = set()     # (module file, item name)
    items: list[A.Item] = []
    diags: list[Diagnostic] = []
    for it in prog.items:
        if not isinstance(it, A.Use):
            items.append(it)
            continue
        name = "::".join(it.path)
        f = module_file(base, it.path).resolve()
        if f in stack:
            diags.append(Diagnostic.at("V002", it.span, f"`use {name}` makes a cycle of modules",
                                       "move the shared items into a third module that both use"))
            continue
        if not f.is_file():
            diags.append(Diagnostic.at("V002", it.span, f"module `{name}` not found: no {'/'.join(it.path)}.vow "
                                       "next to this file or in a folder above it",
                                       f"create {'/'.join(it.path)}.vow"))
            continue
        try:
            sub = parse(f.read_text(encoding="utf-8"), str(f))
        except VowError as e:
            diags.append(Diagnostic.at("V002", it.span, f"module `{name}` does not parse: line {e.diag.line}: "
                                       f"{e.diag.message}", f"run `vow check {f}`"))
            continue
        sub_diags = resolve_uses(sub, f.parent, stack + [f])
        if sub_diags:
            diags.append(Diagnostic.at("V002", it.span, f"module `{name}` has errors: {sub_diags[0].message}",
                                       f"run `vow check {f}`"))
            continue
        checked = compile_program(A.Program(list(sub.items), sub.source, str(f)))
        errs = [d for d in checked.diags if d.severity == "error"]
        if errs:
            diags.append(Diagnostic.at("V002", it.span, f"module `{name}` has {len(errs)} error(s), first at "
                                       f"line {errs[0].line}: {errs[0].message}", f"run `vow check {f}`"))
            continue
        for x in sub.items:
            if isinstance(x, A.TestDecl):
                continue
            src = getattr(x, "vow_file", None) or str(f)
            key = (src, getattr(x, "name", ""))
            if key in included:
                continue
            included.add(key)
            x.vow_file = src   # type: ignore[union-attr]
            if isinstance(x, A.FnDecl) and not x.module:
                x.module = name
            items.append(x)
    prog.items = items
    return diags
