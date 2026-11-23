"""Scene file parsing: text -> SceneNode trees and Cond expressions."""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from functools import reduce
from pathlib import Path

from .expression import BinOp, Card, Cond, Const, DeckCard, Flag, Noise, Not
from .primitives import DIALOGUE


@dataclass
class IfBlock:
    """
    Represents a conditional block with a condition,
    a then-branch, and an optional else-branch.
    """

    condition: str
    then_branch: list[SceneNode] = field(default_factory=list)
    else_branch: list[SceneNode] | None = None


@dataclass
class RandBranch:
    """
    Represents an individual random branch containing
    its arguments and a list of scene nodes.
    """

    args: list[str] = field(default_factory=list)
    body: list[SceneNode] = field(default_factory=list)


@dataclass
class RandBlock:
    """
    Represents a random block containing a list
    of alternative random branches.
    """

    branches: list[RandBranch] = field(default_factory=list)


@dataclass
class Goal:
    """
    Represents a goal with an optional ID, a description,
    a condition, and commands executed upon success.
    """

    id: str | None
    description: str
    condition: str
    success: list[Command] = field(default_factory=list)


@dataclass
class ParsedScene:
    """
    Represents a parsed scene containing the original file content,
    a list of scene nodes, and all goals declared within the scene.
    """

    content: str
    nodes: list[SceneNode] = field(default_factory=list)
    goals: list[Goal] = field(default_factory=list)

    # TODO: Remove this compatibility view after build_scene_regex() uses nodes directly.
    commands: list[Command] = field(default_factory=list)


@dataclass
class Command:
    """
    Represents a command or dialogue in a scene file,
    containing a name and a list of arguments.
    """

    name: str
    args: list[str] = field(default_factory=list)


# A scene node can be a command, a conditional block, a random block or a goal.
SceneNode = Command | IfBlock | RandBlock | Goal


# TODO we might need to define a class for our regular expression that can be built from the parsed scenes. Our own data structure

# Regex for parser
# Matches dialogue lines and extracts the speaker and dialogue text.
DIALOGUE_RE = re.compile(r"^(?P<speaker>\w+)\s*:\s*(?P<text>.*)$")
# Matches command lines and extracts the command name and its arguments.
CMD_RE = re.compile(r"^\+\s*(?P<command>\w+)\s*(?P<args>.*)$")

# Matches block declarations (If, Else, Rand, EndRand, Goal, Condition, Success)
# and extracts the block type and its arguments. "kind" refers to the type of block being parsed.
BLOCK_RE = re.compile(r"^\{\s*(?P<kind>\w+)\s*(?P<args>.*)$")


def parse_scene(file: Path) -> ParsedScene:
    """
    Parses a scene file into a ParsedScene object, preserving
    commands, dialogues, conditional blocks, random branches,
    and goals.
    """
    parsed = ParsedScene(content=file.read_text())

    lines = [
        (n, line.strip())
        for n, line in enumerate(parsed.content.splitlines(), 1)
        if line.strip() and not line.strip().startswith("#")
    ]

    index = 0

    def marker(line):
        """
        Identifies a block marker and returns its type and arguments.
        Returns (None, "") if the line is not a block marker.
        """
        if line == "}":
            return "}", ""

        if m := BLOCK_RE.match(line):
            return m["kind"].lower(), m["args"].strip()

        return None, ""

    def peek_kind():
        """
        Returns the block type of the current unprocessed line
        without advancing the index.
        Returns None if no block marker is found or the file has ended.
        """
        if index < len(lines):
            return marker(lines[index][1])[0]
        return None

    def consume(expected):
        """
        Validates the expected block marker, advances the index,
        and returns its arguments.
        Raises ValueError if the expected marker is not found.
        """
        nonlocal index

        if peek_kind() != expected:
            raise ValueError(f"Expected {expected} in {file}")

        _, args = marker(lines[index][1])
        index += 1
        return args

    def parse_goal(goal_id: str) -> Goal:
        """
        Parses a goal block, including its description,
        condition, and success commands.
        """
        nonlocal index

        # Read the description
        if index >= len(lines) or peek_kind() is not None:
            raise ValueError(f"Missing goal description in {file}")

        description = lines[index][1]
        index += 1

        # Read the condition
        condition = consume("condition")

        if not condition.endswith("}"):
            raise ValueError(f"Invalid goal condition in {file}")

        condition = condition.removesuffix("}").strip()

        # Read the success block
        consume("success")
        success = []

        while index < len(lines) and peek_kind() != "}":
            lineno, line = lines[index]

            if m := CMD_RE.match(line):
                success.append(Command(m["command"].lower(), m["args"].split()))
            else:
                raise ValueError(f"Invalid success command at {file}:{lineno}")

            index += 1

        consume("}")  # Close Success block
        consume("}")  # Close Goal block

        return Goal(
            id=goal_id or None,
            description=description,
            condition=condition,
            success=success,
        )

    def parse_nodes(stop_markers):
        """
        Recursively parses scene nodes until a stopping marker
        or the end of the file is reached.

        Returns the parsed nodes without consuming the stopping marker.
        """
        nonlocal index
        nodes = []

        while index < len(lines):
            lineno, line = lines[index]
            kind, args = marker(line)

            if kind in stop_markers:
                break

            index += 1

            if kind == "if":
                then_branch = parse_nodes({"}"})
                consume("}")

                else_branch = None

                if peek_kind() == "else":
                    consume("else")
                    else_branch = parse_nodes({"}"})
                    consume("}")

                nodes.append(IfBlock(args, then_branch, else_branch))

            elif kind == "rand":
                branches = []

                while True:
                    body = parse_nodes({"rand", "endrand"})
                    branches.append(RandBranch(args.split(), body))

                    if peek_kind() == "endrand":
                        consume("endrand")
                        break

                    args = consume("rand")

                nodes.append(RandBlock(branches))

            elif kind == "goal":
                goal = parse_goal(args)

                # Preserve the goal's position in the scene hierarchy.
                nodes.append(goal)

                # Maintain a scene-level list of all goals.
                parsed.goals.append(goal)

            elif kind is not None:
                raise ValueError(f"Unexpected block {line} at {file}:{lineno}")

            elif m := CMD_RE.match(line):
                nodes.append(Command(m["command"].lower(), m["args"].split()))

            elif m := DIALOGUE_RE.match(line):
                nodes.append(Command(DIALOGUE, [m["speaker"], m["text"]]))

            else:
                print(f"Forgotten line {lineno} in {file}: {line}")

        return nodes

    parsed.nodes = parse_nodes(set())
    return parsed


#########################
### Condition Parsing ###
#########################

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
