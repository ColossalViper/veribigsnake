from dataclasses import dataclass


# ----
# Conditions
# ----
@dataclass(frozen=True)
class Flag:
    name: str


@dataclass(frozen=True)
class Card:
    name: str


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


Cond = Flag | Card | Const | BinOp | Not


# ----
# Regular Expression (KAT)
# ----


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
            return f"flag:{name}"
        case Card(name):
            return name
        case Const(value):
            return str(value).lower()
        case BinOp(op, left, right):
            return f"{_wrap(left, BinOp)} {op} {_wrap(right, BinOp)}"
        case Not(arg):
            return f"not {_wrap(arg, BinOp)}"
    raise TypeError(f"not an expression: {e!r}")


