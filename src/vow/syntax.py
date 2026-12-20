"""Vow abstract syntax tree.

Every node carries a Span so diagnostics can point at exact source positions.
Nodes are plain dataclasses; passes (checker, codegen, prover, mutator) walk them.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Union


@dataclass(frozen=True)
class Span:
    line: int
    col: int

    def __str__(self) -> str:
        return f"{self.line}:{self.col}"


# ---------------------------------------------------------------- types

@dataclass
class TypeRef:
    name: str
    args: list["TypeRef"]
    span: Span

    def __str__(self) -> str:
        if not self.args:
            return self.name
        return f"{self.name}[{', '.join(str(a) for a in self.args)}]"


# ---------------------------------------------------------------- expressions

@dataclass
class IntLit:
    value: int
    span: Span


@dataclass
class FloatLit:
    value: float
    span: Span


@dataclass
class StrLit:
    value: str
    span: Span


@dataclass
class BoolLit:
    value: bool
    span: Span


@dataclass
class UnitLit:
    span: Span


@dataclass
class Name:
    id: str
    span: Span


@dataclass
class ListLit:
    items: list["Expr"]
    span: Span


@dataclass
class Call:
    func: "Expr"
    args: list["Expr"]
    span: Span


@dataclass
class Field:
    obj: "Expr"
    name: str
    span: Span


@dataclass
class Index:
    obj: "Expr"
    index: "Expr"
    span: Span


@dataclass
class Unary:
    op: str
    operand: "Expr"
    span: Span


@dataclass
class Binary:
    op: str
    left: "Expr"
    right: "Expr"
    span: Span


@dataclass
class Try:
    expr: "Expr"
    span: Span


@dataclass
class IfExpr:
    cond: "Expr"
    then: "Block"
    else_: Optional[Union["Block", "IfExpr"]]
    span: Span


@dataclass
class Pattern:
    kind: str                # "wild" | "bind" | "lit" | "ctor"
    name: str = ""           # binding name, or constructor path like "Some" / "Shape.Circle"
    args: list["Pattern"] = field(default_factory=list)
    lit: Optional["Expr"] = None
    span: Span = Span(0, 0)


@dataclass
class Arm:
    pattern: Pattern
    body: "Expr"
    span: Span


@dataclass
class MatchExpr:
    scrutinee: "Expr"
    arms: list[Arm]
    span: Span


@dataclass
class BlockExpr:
    block: "Block"
    span: Span


@dataclass
class StructLit:
    name: str
    fields: list[tuple[str, "Expr"]]
    span: Span


@dataclass
class Quant:
    kind: str                # "forall" | "exists"
    var: str
    domain: "Expr"
    body: "Expr"
    span: Span


@dataclass
class Hole:
    name: str
    span: Span


@dataclass
class Lambda:
    """`fn(x: Int) -> Int { x + 1 }`: a pure function value. It may read `let` bindings around it."""
    params: list["Param"]
    ret: TypeRef
    body: "Block"
    span: Span


Expr = Union[IntLit, FloatLit, StrLit, BoolLit, UnitLit, Name, ListLit, Call, Field, Index,
             Unary, Binary, Try, IfExpr, MatchExpr, BlockExpr, StructLit, Quant, Hole, Lambda]


# ---------------------------------------------------------------- statements

@dataclass
class Let:
    name: str
    type: Optional[TypeRef]
    value: Expr
    mutable: bool
    span: Span


@dataclass
class Assign:
    name: str
    op: str                  # "=", "+=", "-=", "*="
    value: Expr
    span: Span


@dataclass
class While:
    cond: Expr
    invariants: list[Expr]
    decreases: Optional[Expr]
    body: "Block"
    span: Span


@dataclass
class For:
    var: str
    iterable: Expr
    invariants: list[Expr]
    body: "Block"
    span: Span


@dataclass
class Return:
    value: Optional[Expr]
    span: Span


@dataclass
class Assert:
    expr: Expr
    span: Span


@dataclass
class ExprStmt:
    expr: Expr
    span: Span


@dataclass
class Break:
    span: Span


@dataclass
class Continue:
    span: Span


Stmt = Union[Let, Assign, While, For, Return, Assert, ExprStmt, Break, Continue]


@dataclass
class Block:
    stmts: list[Stmt]
    span: Span

    @property
    def tail(self) -> Optional[Expr]:
        """The block's value: its last statement, if that is an expression."""
        if self.stmts and isinstance(self.stmts[-1], ExprStmt):
            return self.stmts[-1].expr
        return None


# ---------------------------------------------------------------- items

@dataclass
class Param:
    name: str
    type: TypeRef
    span: Span


@dataclass
class FnDecl:
    name: str
    params: list[Param]
    ret: TypeRef
    requires: list[Expr]
    ensures: list[Expr]
    effects: list[str]
    decreases: Optional[Expr]
    partial: bool
    examples: list[Expr]
    body: Optional[Block]          # None for extern
    extern_target: Optional[str]
    span: Span
    doc: str = ""
    tparams: list[str] = field(default_factory=list)   # `fn first[T](xs: List[T]) -> Option[T]`
    module: str = ""                                   # "" for the file being compiled, else the module path


@dataclass
class StructDecl:
    name: str
    fields: list[Param]
    invariants: list[Expr]
    span: Span
    doc: str = ""


@dataclass
class Variant:
    name: str
    fields: list[Param]
    span: Span


@dataclass
class EnumDecl:
    name: str
    variants: list[Variant]
    span: Span
    doc: str = ""


@dataclass
class TypeDecl:
    name: str
    base: TypeRef
    predicate: Expr                # uses `self`
    span: Span
    doc: str = ""


@dataclass
class ConstDecl:
    name: str
    type: TypeRef
    value: Expr
    span: Span


@dataclass
class TestDecl:
    name: str
    body: Block
    span: Span


@dataclass
class Use:
    """`use geometry` or `use shapes::circle`: every item of shapes/circle.vow becomes visible."""
    path: list[str]
    span: Span


Item = Union[FnDecl, StructDecl, EnumDecl, TypeDecl, ConstDecl, TestDecl, Use]


@dataclass
class Program:
    items: list[Item]
    source: str = ""
    path: str = "<input>"

    def fns(self) -> list[FnDecl]:
        """This file's own functions (not those brought in with `use`): the ones verified, tested and locked."""
        return [i for i in self.items if isinstance(i, FnDecl) and not i.module]

    def all_fns(self) -> list[FnDecl]:
        return [i for i in self.items if isinstance(i, FnDecl)]
