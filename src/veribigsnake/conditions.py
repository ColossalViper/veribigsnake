"""BSExp conditions parsing: text condition -> Cond expressions."""

from __future__ import annotations

import ast
import re
from functools import reduce

from .expression import BinOp, Card, Cond, Const, DeckCard, Flag, Noise, Not

# Regex for parsing conditions: matches condition atoms (flags, deck cards, etc.)
COND_ATOM_RE = re.compile(r"[\w&:]+")

# Mapping of AST operator types to their string representations for conditions.
COND_OPS: dict[type[ast.AST], str] = {
    ast.And: "and",
    ast.Or: "or",
    ast.Add: "+",
    ast.Sub: "-",
    ast.Mult: "*",
    ast.Div: "/",
    ast.Mod: "%",
    ast.MatMult: "rand",
    ast.Eq: "==",
    ast.NotEq: "!=",
    ast.Lt: "<",
    ast.LtE: "<=",
    ast.Gt: ">",
    ast.GtE: ">=",
}


def _parse_atom(tok: str) -> Cond:
    """Parses a single atom into a Cond."""

    kind, _, name = tok.partition(":")
    if tok == "true":
        return Const(True)
    if tok == "&noise":
        return Noise()
    if kind == "flag":
        return Flag(name)
    if kind == "deck":
        return DeckCard(int(name))
    if name and kind in {"0", "1", "2", "3"}:
        return Card(name, deck=int(kind))
    return Card(tok)


def _cond_from_ast(n: ast.expr, atoms: list[Cond]) -> Cond:
    def f(x):
        return _cond_from_ast(x, atoms)

    match n:
        case ast.Constant(value=int() as v):
            return Const(v)
        case ast.Name(id=i):
            return atoms[int(i[1:])]
        case ast.UnaryOp(op=ast.Not(), operand=x):
            return Not(f(x))
        case ast.BinOp(left=l, op=op, right=r):
            return BinOp(COND_OPS[type(op)], f(l), f(r))
        case ast.BoolOp(op=op, values=vs):
            return reduce(lambda a, b: BinOp(COND_OPS[type(op)], a, b), map(f, vs))
        case ast.Compare(left=l, ops=ops, comparators=rs):
            # a < b < c  ->  a < b and b < c
            terms = [l, *rs]
            return reduce(
                lambda a, b: BinOp("and", a, b),
                (
                    BinOp(COND_OPS[type(o)], f(a), f(b))
                    for o, a, b in zip(ops, terms, terms[1:])
                ),
            )
    raise ValueError(f"Unsupported condition expression: {ast.dump(n)}")


def parse_condition(condition: str) -> Cond:
    """
    Parses a condition string (`{If ...` / `{Condition ...}`) into a Cond,
    using Python's `ast` for standard precedence.
    """

    atoms: list[Cond] = []

    def to_placeholder(m: re.Match) -> str:
        tok = m[0]
        if tok in ("and", "or", "not") or tok.isdigit():
            return tok
        if tok == "rand":
            return "@"
        atoms.append(_parse_atom(tok))
        return f"_{len(atoms) - 1}"

    # Replace condition atoms with placeholders and store them in `atoms`.
    src = COND_ATOM_RE.sub(to_placeholder, condition.replace("}", ""))

    # Parse the modified source into an AST expression
    expr = ast.parse(src.strip(), mode="eval").body, atoms

    # Convert the AST expression into a Cond
    cond = _cond_from_ast(*expr)

    return cond
