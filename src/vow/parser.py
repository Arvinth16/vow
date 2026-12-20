"""Vow parser: tokens -> AST (recursive descent, newline-aware, no semicolons needed)."""
from __future__ import annotations

from typing import Optional

from . import syntax as A
from .diagnostics import Diagnostic, VowError
from .lexer import FOREIGN, Token, tokenize

ASSIGN_OPS = ("=", "+=", "-=", "*=")
CONTINUATION_OPS = ("&&", "||", "==>")
STATEMENT_FOREIGN = {"def", "function", "elif", "throw", "raise", "loop", "try", "catch"}


def parse(src: str, path: str = "<input>") -> A.Program:
    p = Parser(tokenize(src))
    prog = p.program()
    prog.source, prog.path = src, path
    return prog


def parse_expr(src: str) -> A.Expr:
    p = Parser(tokenize(src))
    e = p.expr()
    p.expect_kind("eof")
    return e


class Parser:
    def __init__(self, toks: list[Token]):
        self.toks = toks
        self.pos = 0

    # ------------------------------------------------------------ helpers
    @property
    def tok(self) -> Token:
        return self.toks[self.pos]

    def peek(self, k: int = 1) -> Token:
        return self.toks[min(self.pos + k, len(self.toks) - 1)]

    def advance(self) -> Token:
        t = self.toks[self.pos]
        if self.pos < len(self.toks) - 1:
            self.pos += 1
        return t

    def error(self, msg: str, fix: str = "", tok: Optional[Token] = None) -> VowError:
        t = tok or self.tok
        return VowError(Diagnostic("V001", "error", msg, t.span.line, t.span.col, fix))

    def describe(self, t: Token) -> str:
        return "end of file" if t.kind == "eof" else f"`{t.text}`"

    def expect_op(self, op: str, fix: str = "") -> Token:
        if not self.tok.is_op(op):
            raise self.error(f"expected `{op}`, found {self.describe(self.tok)}", fix)
        return self.advance()

    def expect_kw(self, kw: str) -> Token:
        if not self.tok.is_kw(kw):
            raise self.error(f"expected `{kw}`, found {self.describe(self.tok)}")
        return self.advance()

    def expect_kind(self, kind: str) -> Token:
        if self.tok.kind != kind:
            raise self.error(f"expected {kind}, found {self.describe(self.tok)}")
        return self.advance()

    def ident(self, what: str = "a name") -> Token:
        t = self.tok
        if t.kind != "ident":
            hint = f"`{t.text}` is a keyword" if t.kind == "kw" else ""
            raise self.error(f"expected {what}, found {self.describe(t)}", hint)
        return self.advance()

    def skip_semis(self) -> None:
        while self.tok.is_op(";"):
            self.advance()

    # ------------------------------------------------------------ items
    def program(self) -> A.Program:
        items: list[A.Item] = []
        while self.tok.kind != "eof":
            self.skip_semis()
            if self.tok.kind == "eof":
                break
            items.append(self.item())
        return A.Program(items)

    def item(self) -> A.Item:
        t = self.tok
        if t.is_kw("fn"):
            return self.fn_decl()
        if t.is_kw("extern"):
            self.advance()
            return self.fn_decl(extern=True)
        if t.is_kw("struct"):
            return self.struct_decl()
        if t.is_kw("enum"):
            return self.enum_decl()
        if t.is_kw("type"):
            return self.type_decl()
        if t.is_kw("const"):
            return self.const_decl()
        if t.is_kw("test"):
            return self.test_decl()
        if t.is_kw("use"):
            self.advance()
            path = [self.ident("a module name").text]
            while self.tok.is_op("::"):
                self.advance()
                path.append(self.ident("a module name").text)
            if self.tok.is_op("{") or self.tok.is_op("."):
                raise self.error("`use` imports a whole module", f"write `use {'::'.join(path)}`; every item "
                                 "of the module becomes visible")
            return A.Use(path, t.span)
        if t.kind == "ident" and t.text in FOREIGN:
            raise self.error(f"`{t.text}` is not Vow", f"write {FOREIGN[t.text]}")
        raise self.error(f"expected an item (fn, struct, enum, type, const, extern, test), "
                         f"found {self.describe(t)}")

    def params(self) -> list[A.Param]:
        self.expect_op("(")
        out: list[A.Param] = []
        while not self.tok.is_op(")"):
            name = self.ident("a parameter name")
            self.expect_op(":", "every parameter needs a type: `x: Int`")
            out.append(A.Param(name.text, self.type_ref(), name.span))
            if not self.tok.is_op(")"):
                self.expect_op(",")
        self.advance()
        return out

    def fn_decl(self, extern: bool = False) -> A.FnDecl:
        start = self.expect_kw("fn")
        name = self.ident("a function name")
        tparams: list[str] = []
        if self.tok.is_op("["):
            self.advance()
            while not self.tok.is_op("]"):
                tp = self.ident("a type parameter")
                if not tp.text[:1].isupper():
                    raise self.error("type parameters start with a capital letter", "write `[T]`", tp)
                tparams.append(tp.text)
                if not self.tok.is_op("]"):
                    self.expect_op(",")
            self.advance()
        elif self.tok.is_op("<"):
            raise self.error("type parameters use square brackets", f"write `fn {name.text}[T](...)`")
        params = self.params()
        if not self.tok.is_op("->"):
            raise self.error("expected `->` and a return type",
                             "every function states its return type; use `-> Unit` for none")
        self.advance()
        ret = self.type_ref()
        fn = A.FnDecl(name.text, params, ret, [], [], [], None, False, [], None, None,
                      start.span, start.doc, tparams)
        while True:
            t = self.tok
            if t.is_kw("requires"):
                self.advance(); fn.requires.append(self.expr())
            elif t.is_kw("ensures"):
                self.advance(); fn.ensures.append(self.expr())
            elif t.is_kw("example"):
                self.advance(); fn.examples.append(self.expr())
            elif t.is_kw("decreases"):
                self.advance(); fn.decreases = self.expr()
            elif t.is_kw("partial"):
                self.advance(); fn.partial = True
            elif t.is_kw("effects"):
                self.advance()
                self.expect_op("[", "write effects as a list: `effects [io]`")
                while not self.tok.is_op("]"):
                    fn.effects.append(self.ident("an effect name").text)
                    if not self.tok.is_op("]"):
                        self.expect_op(",")
                self.advance()
            else:
                break
        if extern:
            self.expect_op("=", 'an extern names its Python target: `= "math.sqrt"`')
            fn.extern_target = self.expect_kind("str").value  # type: ignore[assignment]
        else:
            if not self.tok.is_op("{"):
                raise self.error(f"expected a contract clause or `{{`, found {self.describe(self.tok)}",
                                 "clauses are: requires, ensures, effects [..], decreases, partial, "
                                 "example")
            fn.body = self.block()
        return fn

    def struct_decl(self) -> A.StructDecl:
        start = self.expect_kw("struct")
        name = self.ident("a struct name")
        self.expect_op("{")
        fields: list[A.Param] = []
        while not self.tok.is_op("}"):
            f = self.ident("a field name")
            self.expect_op(":")
            fields.append(A.Param(f.text, self.type_ref(), f.span))
            if not self.tok.is_op("}"):
                self.expect_op(",")
        self.advance()
        invs: list[A.Expr] = []
        while self.tok.is_kw("invariant"):
            self.advance()
            invs.append(self.expr())
        return A.StructDecl(name.text, fields, invs, start.span, start.doc)

    def enum_decl(self) -> A.EnumDecl:
        start = self.expect_kw("enum")
        name = self.ident("an enum name")
        self.expect_op("{")
        variants: list[A.Variant] = []
        while not self.tok.is_op("}"):
            v = self.ident("a variant name")
            fields: list[A.Param] = []
            if self.tok.is_op("("):
                fields = self.params()
            variants.append(A.Variant(v.text, fields, v.span))
            if not self.tok.is_op("}"):
                self.expect_op(",")
        self.advance()
        return A.EnumDecl(name.text, variants, start.span, start.doc)

    def type_decl(self) -> A.TypeDecl:
        start = self.expect_kw("type")
        name = self.ident("a type name")
        self.expect_op("=")
        base = self.type_ref()
        self.expect_kw("where")
        pred = self.expr()
        return A.TypeDecl(name.text, base, pred, start.span, start.doc)

    def const_decl(self) -> A.ConstDecl:
        start = self.expect_kw("const")
        name = self.ident("a constant name")
        self.expect_op(":", "constants need a type: `const LIMIT: Int = 10`")
        ty = self.type_ref()
        self.expect_op("=")
        return A.ConstDecl(name.text, ty, self.expr(), start.span)

    def test_decl(self) -> A.TestDecl:
        start = self.expect_kw("test")
        name = self.expect_kind("str")
        return A.TestDecl(name.value, self.block(), start.span)  # type: ignore[arg-type]

    def type_ref(self) -> A.TypeRef:
        if self.tok.is_kw("fn"):     # function type: fn(Int, Str) -> Bool
            start = self.advance()
            self.expect_op("(", "a function type is written `fn(Int) -> Bool`")
            args: list[A.TypeRef] = []
            while not self.tok.is_op(")"):
                args.append(self.type_ref())
                if not self.tok.is_op(")"):
                    self.expect_op(",")
            self.advance()
            self.expect_op("->", "a function type states its result: `fn(Int) -> Bool`")
            args.append(self.type_ref())
            return A.TypeRef("Fn", args, start.span)
        t = self.ident("a type")
        args: list[A.TypeRef] = []
        if self.tok.is_op("[") and not self.tok.nl_before:
            self.advance()
            while not self.tok.is_op("]"):
                args.append(self.type_ref())
                if not self.tok.is_op("]"):
                    self.expect_op(",")
            self.advance()
        elif self.tok.is_op("<"):
            raise self.error("generic arguments use square brackets", f"write {t.text}[...]")
        return A.TypeRef(t.text, args, t.span)

    # ------------------------------------------------------------ statements
    def block(self) -> A.Block:
        start = self.expect_op("{")
        stmts: list[A.Stmt] = []
        while not self.tok.is_op("}"):
            if self.tok.kind == "eof":
                raise self.error("unclosed `{`", "add the matching `}`", start)
            stmts.append(self.stmt())
            self.skip_semis()
        self.advance()
        return A.Block(stmts, start.span)

    def stmt(self) -> A.Stmt:
        t = self.tok
        if t.is_kw("let") or t.is_kw("var"):
            self.advance()
            name = self.ident("a variable name")
            ty = None
            if self.tok.is_op(":"):
                self.advance()
                ty = self.type_ref()
            self.expect_op("=", "bindings need a value: `let x = ...`")
            return A.Let(name.text, ty, self.expr(), t.text == "var", t.span)
        if t.is_kw("while"):
            self.advance()
            cond = self.expr()
            invs: list[A.Expr] = []
            dec = None
            while self.tok.is_kw("invariant", "decreases"):
                if self.advance().text == "invariant":
                    invs.append(self.expr())
                else:
                    dec = self.expr()
            return A.While(cond, invs, dec, self.block(), t.span)
        if t.is_kw("for"):
            self.advance()
            var = self.ident("a loop variable")
            self.expect_kw("in")
            it = self.expr()
            invs = []
            while self.tok.is_kw("invariant"):
                self.advance()
                invs.append(self.expr())
            return A.For(var.text, it, invs, self.block(), t.span)
        if t.is_kw("return"):
            self.advance()
            if self.tok.is_op("}") or self.tok.nl_before or self.tok.is_op(";"):
                return A.Return(None, t.span)
            return A.Return(self.expr(), t.span)
        if t.is_kw("assert"):
            self.advance()
            return A.Assert(self.expr(), t.span)
        if t.is_kw("break"):
            self.advance()
            return A.Break(t.span)
        if t.is_kw("continue"):
            self.advance()
            return A.Continue(t.span)
        if t.kind == "ident":
            nxt = self.peek()
            if nxt.kind == "op" and nxt.text in ASSIGN_OPS and not nxt.nl_before:
                self.advance(); self.advance()
                return A.Assign(t.text, nxt.text, self.expr(), t.span)
            if t.text in STATEMENT_FOREIGN and not (nxt.is_op("(") or nxt.is_op(".")):
                raise self.error(f"`{t.text}` is not Vow", f"write {FOREIGN.get(t.text, 'the Vow form')}")
            if nxt.is_op(".") and self.peek(3).kind == "op" and self.peek(3).text in ASSIGN_OPS \
                    and self.peek(2).kind == "ident":
                raise self.error("fields cannot be assigned in place",
                                 "values are immutable; build a new struct: "
                                 f"`{t.text} = T {{ field: new, ... }}`")
        return A.ExprStmt(self.expr(), t.span)

    # ------------------------------------------------------------ expressions
    def expr(self) -> A.Expr:
        return self.implies()

    def implies(self) -> A.Expr:
        left = self.or_()
        if self.tok.is_op("==>"):
            op = self.advance()
            right = self.implies()
            return A.Binary("==>", left, right, op.span)
        return left

    def _binop_ok(self, ops: tuple[str, ...]) -> bool:
        t = self.tok
        if t.kind == "ident" and t.text in ("and", "or") and not t.nl_before:
            raise self.error(f"`{t.text}` is not Vow", f"write {FOREIGN[t.text]}")
        if not (t.kind == "op" and t.text in ops):
            return False
        return (not t.nl_before) or t.text in CONTINUATION_OPS

    def or_(self) -> A.Expr:
        left = self.and_()
        while self._binop_ok(("||",)):
            op = self.advance()
            left = A.Binary("||", left, self.and_(), op.span)
        return left

    def and_(self) -> A.Expr:
        left = self.cmp()
        while self._binop_ok(("&&",)):
            op = self.advance()
            left = A.Binary("&&", left, self.cmp(), op.span)
        return left

    def cmp(self) -> A.Expr:
        ops = ("==", "!=", "<", "<=", ">", ">=")
        left = self.add()
        if self._binop_ok(ops):
            op = self.advance()
            right = self.add()
            if self._binop_ok(ops):
                raise self.error("comparisons do not chain",
                                 "write `a < b && b < c` instead of `a < b < c`")
            return A.Binary(op.text, left, right, op.span)
        return left

    def add(self) -> A.Expr:
        left = self.mul()
        while self._binop_ok(("+", "-", "++")):
            op = self.advance()
            left = A.Binary(op.text, left, self.mul(), op.span)
        return left

    def mul(self) -> A.Expr:
        left = self.unary()
        while self._binop_ok(("*", "/", "%")):
            op = self.advance()
            left = A.Binary(op.text, left, self.unary(), op.span)
        return left

    def unary(self) -> A.Expr:
        t = self.tok
        if t.is_op("-") or t.is_op("!"):
            self.advance()
            return A.Unary(t.text, self.unary(), t.span)
        if t.kind == "ident" and t.text == "not":
            raise self.error("`not` is not Vow", "write `!`")
        return self.postfix()

    def postfix(self) -> A.Expr:
        e = self.primary()
        while True:
            t = self.tok
            if t.is_op("(") and not t.nl_before:
                self.advance()
                args: list[A.Expr] = []
                while not self.tok.is_op(")"):
                    args.append(self.expr())
                    if not self.tok.is_op(")"):
                        self.expect_op(",", "separate arguments with `,`")
                self.advance()
                e = A.Call(e, args, t.span)
            elif t.is_op("[") and not t.nl_before:
                self.advance()
                idx = self.expr()
                if self.tok.is_op(":") or self.tok.is_op(".."):
                    raise self.error("slice syntax is not Vow", "use `slice(xs, start, end)`")
                self.expect_op("]")
                e = A.Index(e, idx, t.span)
            elif t.is_op("."):
                self.advance()
                name = self.ident("a field name")
                e = A.Field(e, name.text, name.span)
            elif t.is_op("?") and not t.nl_before:
                self.advance()
                e = A.Try(e, t.span)
            else:
                return e

    def primary(self) -> A.Expr:
        t = self.tok
        if t.kind == "int":
            self.advance(); return A.IntLit(t.value, t.span)  # type: ignore[arg-type]
        if t.kind == "float":
            self.advance(); return A.FloatLit(t.value, t.span)  # type: ignore[arg-type]
        if t.kind == "str":
            self.advance(); return A.StrLit(t.value, t.span)  # type: ignore[arg-type]
        if t.is_kw("true") or t.is_kw("false"):
            self.advance(); return A.BoolLit(t.text == "true", t.span)
        if t.is_kw("hole"):
            self.advance(); return A.Hole(f"hole@{t.span}", t.span)
        if t.is_op("("):
            self.advance()
            if self.tok.is_op(")"):
                self.advance(); return A.UnitLit(t.span)
            e = self.expr()
            if self.tok.is_op(","):
                raise self.error("tuples are not part of Vow", "declare a struct with named fields")
            self.expect_op(")")
            return e
        if t.is_op("["):
            self.advance()
            items: list[A.Expr] = []
            while not self.tok.is_op("]"):
                items.append(self.expr())
                if not self.tok.is_op("]"):
                    self.expect_op(",")
            self.advance()
            return A.ListLit(items, t.span)
        if t.is_op("{"):
            return A.BlockExpr(self.block(), t.span)
        if t.is_kw("fn"):
            self.advance()
            if self.tok.kind == "ident":
                raise self.error("named functions are declared at the top level",
                                 "a function value is written `fn(x: Int) -> Int { x + 1 }`")
            params = self.params()
            self.expect_op("->", "a function value states its result type: `fn(x: Int) -> Int { ... }`")
            ret = self.type_ref()
            return A.Lambda(params, ret, self.block(), t.span)
        if t.is_kw("if"):
            return self.if_expr()
        if t.is_kw("match"):
            return self.match_expr()
        if t.is_kw("forall") or t.is_kw("exists"):
            self.advance()
            var = self.ident("a bound variable")
            self.expect_kw("in")
            dom = self.postfix()
            self.expect_op(":", "write `forall i in range(0, n): body`")
            body = self.expr()
            return A.Quant(t.text, var.text, dom, body, t.span)
        if t.kind == "ident":
            if t.text in ("null", "nil", "undefined"):
                raise self.error(f"`{t.text}` is not Vow", "absence is `None`, an Option[T]")
            self.advance()
            if self.tok.is_op("{") and t.text[:1].isupper() and self._struct_lit_ahead():
                return self.struct_lit(t)
            return A.Name(t.text, t.span)
        raise self.error(f"expected an expression, found {self.describe(t)}")

    def _struct_lit_ahead(self) -> bool:
        a, b = self.peek(1), self.peek(2)
        return a.is_op("}") or (a.kind == "ident" and b.is_op(":"))

    def struct_lit(self, name: Token) -> A.StructLit:
        self.expect_op("{")
        fields: list[tuple[str, A.Expr]] = []
        while not self.tok.is_op("}"):
            f = self.ident("a field name")
            self.expect_op(":", "struct fields are written `name: value`")
            fields.append((f.text, self.expr()))
            if not self.tok.is_op("}"):
                self.expect_op(",")
        self.advance()
        return A.StructLit(name.text, fields, name.span)

    def if_expr(self) -> A.IfExpr:
        t = self.expect_kw("if")
        cond = self.expr()
        then = self.block()
        else_: Optional[A.Block | A.IfExpr] = None
        if self.tok.is_kw("else"):
            self.advance()
            if self.tok.is_kw("if"):
                else_ = self.if_expr()
            else:
                else_ = self.block()
        elif self.tok.kind == "ident" and self.tok.text == "elif":
            raise self.error("`elif` is not Vow", "write `else if`")
        return A.IfExpr(cond, then, else_, t.span)

    def match_expr(self) -> A.MatchExpr:
        t = self.expect_kw("match")
        scrut = self.expr()
        self.expect_op("{")
        arms: list[A.Arm] = []
        while not self.tok.is_op("}"):
            pat = self.pattern()
            self.expect_op("=>", "match arms are written `pattern => expression`")
            body = self.expr()
            arms.append(A.Arm(pat, body, pat.span))
            if self.tok.is_op(","):
                self.advance()
        self.advance()
        return A.MatchExpr(scrut, arms, t.span)

    def pattern(self) -> A.Pattern:
        t = self.tok
        if t.kind == "ident" and t.text == "_":
            self.advance()
            return A.Pattern("wild", span=t.span)
        if t.kind in ("int", "str") or t.is_kw("true", "false") or t.is_op("-"):
            lit = self.unary()
            return A.Pattern("lit", lit=lit, span=t.span)
        if t.kind == "ident":
            self.advance()
            name = t.text
            if self.tok.is_op("."):
                self.advance()
                name = f"{name}.{self.ident('a variant name').text}"
            is_ctor = name[:1].isupper() or "." in name
            args: list[A.Pattern] = []
            if self.tok.is_op("(") and not self.tok.nl_before:
                self.advance()
                while not self.tok.is_op(")"):
                    args.append(self.pattern())
                    if not self.tok.is_op(")"):
                        self.expect_op(",")
                self.advance()
                is_ctor = True
            if is_ctor:
                return A.Pattern("ctor", name=name, args=args, span=t.span)
            return A.Pattern("bind", name=name, span=t.span)
        raise self.error(f"expected a pattern, found {self.describe(t)}")
