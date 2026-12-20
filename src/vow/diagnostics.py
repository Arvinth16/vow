"""Structured diagnostics.

Vow's diagnostics are written for an agent to act on: every one has a stable code,
an exact location, a one-line message, and a concrete `fix` suggestion. `vow explain CODE`
prints the longer catalogue entry below.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from typing import Optional

from .syntax import Span


class VowError(Exception):
    """Raised by the front end when it cannot continue (parse errors)."""

    def __init__(self, diag: "Diagnostic"):
        super().__init__(diag.message)
        self.diag = diag


@dataclass
class Diagnostic:
    code: str
    severity: str            # "error" | "warning" | "info"
    message: str
    line: int
    col: int
    fix: str = ""
    context: dict = field(default_factory=dict)

    @staticmethod
    def at(code: str, span: Span, message: str, fix: str = "", severity: str = "error",
           **context) -> "Diagnostic":
        return Diagnostic(code, severity, message, span.line, span.col, fix, dict(context))

    def human(self, path: str = "") -> str:
        loc = f"{path}:{self.line}:{self.col}" if path else f"{self.line}:{self.col}"
        out = f"{loc}: {self.severity}[{self.code}]: {self.message}"
        if self.fix:
            out += f"\n    fix: {self.fix}"
        for k, v in self.context.items():
            out += f"\n    {k}: {v}"
        return out

    def to_dict(self) -> dict:
        return asdict(self)


def dumps(diags: list[Diagnostic]) -> str:
    return json.dumps([d.to_dict() for d in diags], indent=2)


# The catalogue. Codes are stable; an agent can rely on them.
CATALOGUE: dict[str, tuple[str, str]] = {
    "V001": ("Syntax error", "The parser could not read this text. The message names the token it "
             "expected. Vow has one canonical spelling for each construct: `&&`, `||`, `!` (not "
             "`and`/`or`/`not`), `fn name(x: T) -> R`, and no semicolons are needed."),
    "V002": ("Unknown name", "A variable, function or type is used but never defined. Check spelling; "
             "Vow has no implicit imports and no globals other than `const` items."),
    "V003": ("Type mismatch", "An expression has a different type from the one required. Vow never "
             "converts implicitly: use `to_float(i)`, `to_str(i)`, or a refinement constructor "
             "like `Cents(x)`."),
    "V004": ("Wrong number of arguments", "A call passes a different number of arguments from the "
             "function's parameters."),
    "V005": ("Non-exhaustive match", "A `match` does not handle every case. List every enum variant "
             "(or Some/None, Ok/Err, true/false), or add a final `_ =>` arm. Missing cases are where "
             "bugs hide, so prefer listing them."),
    "V006": ("Effect not declared", "A function calls something with an effect (io, fs, net, rand, "
             "time) that its own `effects [...]` clause does not list. Functions are pure unless they "
             "say otherwise. Add the effect to the caller, or move the effectful call out to `main`."),
    "V007": ("Missing contract", "A public function that returns a value has no `ensures` clause. "
             "Say what the result means: a relation between inputs and `result`."),
    "V008": ("Assignment to immutable", "`let` bindings never change. Declare with `var` to allow "
             "reassignment."),
    "V009": ("Missing termination measure", "A `while` loop or a recursive function needs a "
             "`decreases` expression: a non-negative Int that strictly shrinks each iteration or call. "
             "Mark the function `partial` only if it may legitimately run forever."),
    "V010": ("Hole", "A `hole` stands where code is missing. The diagnostic lists its expected type "
             "and the variables in scope. Fill it in."),
    "V011": ("Duplicate definition", "Two items or bindings share a name in the same scope. Vow "
             "forbids shadowing so each name means one thing."),
    "V012": ("Bad `?`", "`?` unwraps a Result or Option and returns early on Err/None. It can only be "
             "used inside a function whose return type is the same kind (Result with the same error "
             "type, or Option)."),
    "V013": ("Contract uses effects", "Contracts must be pure: they are checked at run time, proved "
             "statically, and turned into tests."),
    "V014": ("Missing return value", "The function's body does not produce a value of the return type "
             "on every path. End the block with an expression or `return`."),
    "V015": ("Cannot infer type", "An empty list `[]` or `empty_map()` needs its type: write "
             "`let xs: List[Int] = []`."),
    "V016": ("Trivial contract", "An `ensures` clause is always true (e.g. `ensures true`, or it does "
             "not mention `result`). It promises nothing, so it can't catch a bug."),
    "V017": ("Unsupported construct", "This construct isn't part of Vow (yet). The message suggests the "
             "Vow way to write it."),
    # obligations (reported by check/test/prove)
    "P100": ("Obligation proved", "The SMT solver proved this obligation for every input that meets "
             "the function's `requires`."),
    "P101": ("Obligation refuted", "The solver found inputs that break this obligation. When the "
             "counterexample is marked `confirmed`, Vow ran the compiled code on it and saw it fail."),
    "P102": ("Obligation unknown", "The solver could not decide this obligation (outside the provable "
             "fragment, or it timed out). It is still checked at run time and by property tests. "
             "Adding a loop `invariant` or a stronger callee `ensures` often lets it be proved."),
    "T200": ("Property test failure", "Random inputs that satisfy `requires` made the function break a "
             "contract or crash. The minimal failing input is shown. Fix the code, not the contract, "
             "unless the contract is wrong about the intent."),
    "T201": ("Example failure", "An `example` clause evaluated to false."),
    "T202": ("Requires too strict to sample", "Random generation could not find inputs that satisfy "
             "`requires`. Add `example` clauses, or loosen the precondition if it is stricter than the "
             "intent."),
    "A300": ("Surviving mutant", "Vow changed the function's code (e.g. `<` to `<=`) and every "
             "contract, example and test still passed. Your contract does not rule out this wrong "
             "program. Strengthen `ensures` or add an `example` that the mutant would fail. If the "
             "mutant is equivalent to the original, ignore it."),
}


def explain(code: str) -> Optional[str]:
    entry = CATALOGUE.get(code.upper())
    if entry is None:
        return None
    title, body = entry
    return f"{code.upper()}: {title}\n\n{body}"
