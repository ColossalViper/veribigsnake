"""Cond and BSExp dataclasses, KAT macros, to_str and simplify (phase 3)."""

from dataclasses import dataclass


# ----
# Conditions
# ----
@dataclass(frozen=True)
class Flag:
    name: str


@dataclass(frozen=True)
class Card:
    """`wood` (any deck played it) or `0:wood` (deck 0 played it)."""

    name: str
    deck: int | None = None


@dataclass(frozen=True)
class DeckCard:
    """`deck:1`: name of the card deck 1 played (string-valued)."""

    deck: int


@dataclass(frozen=True)
class Noise:
    """`&noise`: some played card carried a scene."""


# TODO Idk if this is necessary
# TODO we need to make Skip and Fail to work as True and False
@dataclass(frozen=True)
class Const:
    value: int | bool


@dataclass(frozen=True)
class BinOp:
    op: str  # + * <= == and or ...
    left: "Cond"
    right: "Cond"


@dataclass(frozen=True)
class Not:
    arg: "Cond"


Cond = Flag | Card | DeckCard | Noise | Const | BinOp | Not


# ----
# Regular Expression (KAT)
# ----


# TODO maybe Skip and Fail should be different names
# TODO maybe Skip and Fail should be True and False as well
@dataclass(frozen=True)
class Skip:
    pass


@dataclass(frozen=True)
class Fail:
    pass


@dataclass(frozen=True)
class Prim:
    name: str
    args: tuple[str, ...] = ()


@dataclass(frozen=True)
class Test:
    cond: Cond


@dataclass(frozen=True)
class Seq:
    items: tuple["BSExp", ...]


@dataclass(frozen=True)
class Branch:
    items: tuple["BSExp", ...]


@dataclass(frozen=True)
class Star:
    body: "BSExp"


BSExp = Skip | Fail | Prim | Test | Seq | Branch | Star


# ----
# Macros
# ----


def If(cond: Cond, then: BSExp) -> BSExp:
    """if c then p  =  [c] ; p"""
    return Seq((Test(cond), then))


def IfElse(cond: Cond, then: BSExp, else_: BSExp | None = None) -> BSExp:
    """if c then p else q  =  [c] ; p + [not c] ; q"""
    return Branch(
        (
            Seq((Test(cond), then)),
            Seq((Test(Not(cond)), Skip() if else_ is None else else_)),
        ),
    )


def While(cond: Cond, body: BSExp) -> BSExp:
    """while c do p  =  ([c] ; p)* ; [not c]"""
    return Seq(
        (
            Star(Seq((Test(cond), body))),
            Test(Not(cond)),
        )
    )


# ----
# Pretty printing BS Regular Expression.
#
# Precedence: * > ; > +
# ----


def _wrap(e: "BSExp | Cond", *types: type) -> str:
    """to_str(e), parenthesized if e is one of `types`."""
    s = to_str(e)
    return f"({s})" if isinstance(e, types) else s


def to_str(e: BSExp | Cond) -> str:
    match e:
        case Skip():
            return "1"
        case Fail():
            return "0"
        case Prim(name, args):
            return f"{name}({', '.join(args)})" if args else name
        case Test(cond):
            return f"[{to_str(cond)}]"
        case Seq(items):
            return " ; ".join(_wrap(i, Branch) for i in items) or "1"
        case Branch(items):
            return " + ".join(map(to_str, items)) or "0"
        case Star(body):
            return f"{_wrap(body, Seq, Branch)}*"
        case Flag(name):
            # TODO what better?
            # return f"flag:{name}"
            return f"flag({name})"
        case Card(name, deck):
            return name if deck is None else f"{deck}:{name}"
        case DeckCard(deck):
            return f"deck:{deck}"
        case Noise():
            return "&noise"
        case Const(value):
            return str(value).lower()
        case BinOp(op, left, right):
            return f"{_wrap(left, BinOp)} {op} {_wrap(right, BinOp)}"
        case Not(arg):
            return f"not {_wrap(arg, BinOp)}"
    raise TypeError(f"not an expression: {e!r}")


# ----
# Simplification (KAT identities), bottom-up
# ----


def simplify(e: BSExp) -> BSExp:
    """1;e = e,  0;e = 0,  e+0 = e,  e+e = e,  1* = 0* = 1,  (e*)* = e*, flatten ; and +."""
    match e:
        case Seq(items):
            flat = []
            for i in map(simplify, items):
                if isinstance(i, Fail):
                    return Fail()
                flat.extend(
                    i.items
                    if isinstance(i, Seq)
                    else ()
                    if isinstance(i, Skip)
                    else (i,)
                )
            return (
                Skip() if not flat else flat[0] if len(flat) == 1 else Seq(tuple(flat))
            )
        case Branch(items):
            flat = []
            for i in map(simplify, items):
                flat.extend(
                    i.items
                    if isinstance(i, Branch)
                    else ()
                    if isinstance(i, Fail)
                    else (i,)
                )
            flat = list(dict.fromkeys(flat))  # dedupe, keep order
            return (
                Fail()
                if not flat
                else flat[0]
                if len(flat) == 1
                else Branch(tuple(flat))
            )
        case Star(body):
            body = simplify(body)
            if isinstance(body, (Skip, Fail)):
                return Skip()
            return body if isinstance(body, Star) else Star(body)
    return e
