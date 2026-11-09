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
