"""Render AST back to canonical Vow source (used in diagnostics, mutation reports, fmt)."""
from __future__ import annotations

from . import syntax as A

PREC = {"==>": 1, "||": 2, "&&": 3, "==": 4, "!=": 4, "<": 4, "<=": 4, ">": 4, ">=": 4,
        "+": 5, "-": 5, "++": 5, "*": 6, "/": 6, "%": 6}


def expr(e: A.Expr, parent: int = 0) -> str:
    if isinstance(e, A.IntLit):
        return str(e.value)
    if isinstance(e, A.FloatLit):
        return repr(e.value)
    if isinstance(e, A.StrLit):
        s = e.value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
        return f'"{s}"'
    if isinstance(e, A.BoolLit):
        return "true" if e.value else "false"
    if isinstance(e, A.UnitLit):
        return "()"
    if isinstance(e, A.Name):
        return e.id
    if isinstance(e, A.Hole):
        return "hole"
    if isinstance(e, A.ListLit):
        return "[" + ", ".join(expr(i) for i in e.items) + "]"
    if isinstance(e, A.Call):
        return f"{expr(e.func, 9)}(" + ", ".join(expr(a) for a in e.args) + ")"
    if isinstance(e, A.Field):
        return f"{expr(e.obj, 9)}.{e.name}"
    if isinstance(e, A.Index):
        return f"{expr(e.obj, 9)}[{expr(e.index)}]"
    if isinstance(e, A.Try):
        return f"{expr(e.expr, 9)}?"
    if isinstance(e, A.Unary):
        return f"{e.op}{expr(e.operand, 8)}"
    if isinstance(e, A.Binary):
        p = PREC[e.op]
        rp = p + 1 if e.op != "==>" else p
        lp = p if e.op != "==>" else p + 1
        s = f"{expr(e.left, lp)} {e.op} {expr(e.right, rp)}"
        return f"({s})" if p < parent else s
    if isinstance(e, A.StructLit):
        return f"{e.name} {{ " + ", ".join(f"{n}: {expr(v)}" for n, v in e.fields) + " }"
    if isinstance(e, A.Quant):
        s = f"{e.kind} {e.var} in {expr(e.domain, 9)}: {expr(e.body)}"
        return f"({s})" if parent > 0 else s
    if isinstance(e, A.IfExpr):
        s = f"if {expr(e.cond)} {block_inline(e.then)}"
        if e.else_ is not None:
            s += " else " + (expr(e.else_) if isinstance(e.else_, A.IfExpr) else block_inline(e.else_))
        return f"({s})" if parent > 0 else s
    if isinstance(e, A.MatchExpr):
        arms = ", ".join(f"{pattern(a.pattern)} => {expr(a.body)}" for a in e.arms)
        s = f"match {expr(e.scrutinee)} {{ {arms} }}"
        return f"({s})" if parent > 0 else s
    if isinstance(e, A.BlockExpr):
        return block_inline(e.block)
    if isinstance(e, A.Lambda):
        ps = ", ".join(f"{p.name}: {p.type}" for p in e.params)
        return f"fn({ps}) -> {e.ret} {block_inline(e.body)}"
    return f"<{type(e).__name__}>"


def pattern(p: A.Pattern) -> str:
    if p.kind == "wild":
        return "_"
    if p.kind == "bind":
        return p.name
    if p.kind == "lit":
        return expr(p.lit)  # type: ignore[arg-type]
    if p.args:
        return f"{p.name}(" + ", ".join(pattern(a) for a in p.args) + ")"
    return p.name


def stmt(s: A.Stmt) -> str:
    if isinstance(s, A.Let):
        kw = "var" if s.mutable else "let"
        ty = f": {s.type}" if s.type else ""
        return f"{kw} {s.name}{ty} = {expr(s.value)}"
    if isinstance(s, A.Assign):
        return f"{s.name} {s.op} {expr(s.value)}"
    if isinstance(s, A.Return):
        return "return" if s.value is None else f"return {expr(s.value)}"
    if isinstance(s, A.Assert):
        return f"assert {expr(s.expr)}"
    if isinstance(s, A.While):
        return f"while {expr(s.cond)} {{ ... }}"
    if isinstance(s, A.For):
        return f"for {s.var} in {expr(s.iterable)} {{ ... }}"
    if isinstance(s, A.ExprStmt):
        return expr(s.expr)
    if isinstance(s, A.Break):
        return "break"
    if isinstance(s, A.Continue):
        return "continue"
    return f"<{type(s).__name__}>"


def block_inline(b: A.Block) -> str:
    if not b.stmts:
        return "{ }"
    return "{ " + "; ".join(stmt(s) for s in b.stmts) + " }"
