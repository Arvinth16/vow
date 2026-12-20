"""Vow lexer: source text -> tokens. Tracks whether a newline precedes each token,
which the parser uses to end statements without semicolons."""
from __future__ import annotations

from dataclasses import dataclass

from .syntax import Span
from .diagnostics import Diagnostic, VowError

KEYWORDS = {
    "fn", "let", "var", "if", "else", "match", "while", "for", "in", "return", "assert",
    "requires", "ensures", "effects", "decreases", "invariant", "partial", "example",
    "extern", "struct", "enum", "type", "where", "const", "test", "true", "false",
    "forall", "exists", "hole", "break", "continue", "use",
}

# Longest first so that "==>" wins over "==".
OPERATORS = [
    "==>", "...",
    "==", "!=", "<=", ">=", "&&", "||", "++", "+=", "-=", "*=", "->", "=>", "::",
    "<", ">", "!", "+", "-", "*", "/", "%", "=", ":", ",", ".", "(", ")", "[", "]",
    "{", "}", "?", ";", "&", "|",
]

# Spellings from other languages that Vow rejects with a pointer to the canonical form.
FOREIGN = {
    "and": "&&", "or": "||", "not": "!", "null": "None (an Option)", "nil": "None (an Option)",
    "None_": "None", "elif": "else if", "def": "fn", "function": "fn", "const_": "const",
    "throw": "return Err(...)", "raise": "return Err(...)", "try": "the `?` operator on a Result",
    "catch": "match on a Result", "loop": "while cond ... decreases ...", "mut": "var",
    "self_": "self", "import": "use", "lambda": "fn(x: T) -> U { ... }",
}


@dataclass
class Token:
    kind: str        # "ident" | "int" | "float" | "str" | "op" | "kw" | "eof"
    text: str
    span: Span
    nl_before: bool
    value: object = None
    doc: str = ""    # accumulated /// doc comment preceding the token

    def is_op(self, *ops: str) -> bool:
        return self.kind == "op" and self.text in ops

    def is_kw(self, *kws: str) -> bool:
        return self.kind == "kw" and self.text in kws


def _err(line: int, col: int, msg: str, fix: str = "") -> VowError:
    return VowError(Diagnostic("V001", "error", msg, line, col, fix))


def tokenize(src: str) -> list[Token]:
    toks: list[Token] = []
    i, line, col = 0, 1, 1
    nl = True
    doc_lines: list[str] = []
    n = len(src)
    while i < n:
        c = src[i]
        if c == "\n":
            i += 1; line += 1; col = 1; nl = True
            continue
        if c in " \t\r":
            i += 1; col += 1
            continue
        if src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j == -1 else j
            text = src[i:j]
            if text.startswith("///"):
                doc_lines.append(text[3:].strip())
            col += j - i; i = j
            continue
        if src.startswith("/*", i):
            raise _err(line, col, "block comments are not part of Vow", "use `//` line comments")
        start = Span(line, col)
        doc = "\n".join(doc_lines)
        if c.isdigit():
            j = i
            while j < n and (src[j].isdigit() or src[j] == "_"):
                j += 1
            is_float = False
            if j + 1 < n and src[j] == "." and src[j + 1].isdigit():
                is_float = True
                j += 1
                while j < n and (src[j].isdigit() or src[j] == "_"):
                    j += 1
            if j < n and src[j] in "eE" and is_float:
                k = j + 1
                if k < n and src[k] in "+-":
                    k += 1
                if k < n and src[k].isdigit():
                    j = k
                    while j < n and src[j].isdigit():
                        j += 1
            text = src[i:j]
            clean = text.replace("_", "")
            if len(clean) > 4000:
                raise _err(line, col, f"number literal has {len(clean)} digits (limit 4000)",
                           "compute large numbers (e.g. `pow(10, 5000)`) instead of writing them out")
            tok = Token("float" if is_float else "int", text, start, nl,
                        float(clean) if is_float else int(clean), doc)
            toks.append(tok)
            col += j - i; i = j; nl = False; doc_lines = []
            continue
        if c.isalpha() or c == "_":
            j = i
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            text = src[i:j]
            kind = "kw" if text in KEYWORDS else "ident"
            toks.append(Token(kind, text, start, nl, None, doc))
            col += j - i; i = j; nl = False; doc_lines = []
            continue
        if c == '"':
            j = i + 1
            buf: list[str] = []
            while True:
                if j >= n or src[j] == "\n":
                    raise _err(line, col, "unterminated string literal", 'close it with `"`')
                ch = src[j]
                if ch == '"':
                    j += 1
                    break
                if ch == "\\":
                    if j + 1 >= n:
                        raise _err(line, col, "unterminated escape")
                    esc = src[j + 1]
                    mapping = {"n": "\n", "t": "\t", '"': '"', "\\": "\\", "r": "\r", "0": "\0"}
                    if esc not in mapping:
                        raise _err(line, col + (j - i), f"unknown escape `\\{esc}`",
                                   "use one of \\n \\t \\r \\0 \\\" \\\\")
                    buf.append(mapping[esc]); j += 2
                    continue
                buf.append(ch); j += 1
            toks.append(Token("str", src[i:j], start, nl, "".join(buf), doc))
            col += j - i; i = j; nl = False; doc_lines = []
            continue
        for op in OPERATORS:
            if src.startswith(op, i):
                toks.append(Token("op", op, start, nl, None, doc))
                i += len(op); col += len(op); nl = False; doc_lines = []
                break
        else:
            raise _err(line, col, f"unexpected character {c!r}")
    toks.append(Token("eof", "", Span(line, col), True))
    return toks
