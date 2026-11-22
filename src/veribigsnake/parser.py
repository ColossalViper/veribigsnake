from __future__ import annotations

import argparse
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from pprint import pprint

from .expression import (
    Branch,
    BSExp,
    Prim,
    Seq,
    Skip,
    Star,
    to_str,
)
from .primitives import (
    DIALOGUE,
    PRIMITIVES_TO_KEEP,
)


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


# TODO We want to give a name to all the primitives (either here or in parser)
# Both for parsing the scene files (case insensitive) and for the names of the primitives in the regular expression
# TODO we might want to give arguments to the primitives
CMD_NEWSCENE = "newscene"
CMD_CARDADD = "cardadd"
CMD_CARDREMOVE = "cardremove"
CMD_SETFLAG = "setflag"
CMD_ADDFLAG = "addflag"
CMD_CHANGEBACK = "changeback"
DIALOGUE = "dialogue"  # TODO we will need to parse dialogue lines into a primitive like dialogue(speaker, text) or something like that

# TODO addCard and cardAdd

# TODO gotomenu is a 0

# TODO {Actions : not used anymore, might not be necessary to parse
# TODO {EndText : not used anymore, might not be necessary to parse


# TODO We want to define a set of primitives (game commands) we are interested on. The rest of them we can ignore when building the regular expression.
# This will be used when building the regex, we include every primitive in parsing
PRIMITIVES_TO_KEEP = {
    CMD_NEWSCENE,
    CMD_CARDADD,
    CMD_CARDREMOVE,
    CMD_SETFLAG,
    # We will not look at these ones, probably:
    # CMD_CHANGEBACK,
    # DIALOGUE,
}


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

    # TODO temporary method to support legacy ParsedScene object.
    # To remove once parser.build_scene_regex() method is updated to support the new ParsedScene object
    def flatten_commands(nodes: list[SceneNode]) -> list[Command]:
        """
        Build the legacy flat command view used by build_scene_regex().

        Remove this helper and ParsedScene.commands when build_scene_regex()
        is updated to preserve block structure while building expressions.
        """
        commands = []
        for node in nodes:
            if isinstance(node, Command):
                commands.append(node)
            elif isinstance(node, IfBlock):
                commands.extend(flatten_commands(node.then_branch))
                if node.else_branch is not None:
                    commands.extend(flatten_commands(node.else_branch))
            elif isinstance(node, RandBlock):
                for branch in node.branches:
                    commands.extend(flatten_commands(branch.body))
        return commands

    parsed.commands = flatten_commands(parsed.nodes)
    return parsed


def build_scene_regex(parsed_scene: ParsedScene) -> BSExp:
    regex = Skip()
    for cmd in parsed_scene.commands:
        if cmd.name in PRIMITIVES_TO_KEEP:
            regex = Seq((regex, Prim(name=cmd.name, args=tuple(cmd.args))))

    return regex


def build_regex(parsed_scenes: dict[Path, ParsedScene], entrypoint: Path) -> BSExp:
    """
    Build a regular expression from the parsed scenes.
    """

    scenes_bsexp = {}
    conditions_scenes_bsexp = defaultdict(lambda: Skip())

    # Get all scenes regex
    for scene_path, scene in parsed_scenes.items():
        # TODO probably need to return something conditions
        scenes_bsexp[scene_path] = build_scene_regex(scene)

    # TODO Get all scenes conditions

    # Introduce all the scenes in the parsed_scenes (including the entrypoint) in the regex with conditions
    all_scene_bsexp = Skip()
    for scene_path in scenes_bsexp:
        guarded_scene_bsexp = Seq(
            (
                conditions_scenes_bsexp[scene_path],
                scenes_bsexp[scene_path],
            )
        )
        all_scene_bsexp = Branch((all_scene_bsexp, guarded_scene_bsexp))
    all_scene_bsexp = Star(all_scene_bsexp)

    # Introduce the entrypoint scene
    game_bsexp = Seq((scenes_bsexp[entrypoint], all_scene_bsexp))

    return game_bsexp


# TODO we can ignore those files/scenes that are never accessed from the entrypoint


def parser(
    file: Path | None = None,
    dir: Path | None = None,
    entrypoint: Path | None = None,
) -> BSExp:
    """
    Parse a single file, or every scene reachable from entrypoint (relative to dir).
    """

    parsing_output = {}

    # Parsing Phase 1 - Parse all the scenes
    if file:
        entrypoint_path = file
        parsing_output[file] = parse_scene(file)
    else:
        assert dir and entrypoint, "pass file, or dir and entrypoint"

        entrypoint_path = dir / entrypoint
        if not entrypoint_path.is_file():
            raise ValueError(f"entrypoint {entrypoint} is not a file in {dir}")

        # Parse all scenes in dir
        # TODO this is for now. After parsing all the scenes we should build the regular expression, maybe in a next block using the parsing_output
        for scene_file in dir.glob("*.txt"):
            parsing_output[scene_file] = parse_scene(scene_file)

    # DEBUG
    for f, parsed_f in parsing_output.items():
        print(f"Parsed {f}:")
        for cmd in parsed_f.commands:
            print(f"  {cmd.name} {' '.join(cmd.args)}")
        print("-" * 20)

    # Outputing parsed output
    print("ParsedScene object:")
    for f, parsed_f in parsing_output.items():
        print(f"Parsed {f}:")
        pprint(parsed_f.nodes)

        print("Scene goals:")
        pprint(parsed_f.goals)
    print()

    # Parsing Phase 2 - Build the regular expression
    game_bsexp = build_regex(parsing_output, entrypoint_path)

    # Parsing Phase 3 - Simplify the regular expression (maybe remove 1;1, etc.)
    # TODO simplify the regular expression

    return game_bsexp


def main():
    ap = argparse.ArgumentParser()
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--file", type=Path)
    group.add_argument("--dir", type=Path)
    ap.add_argument(
        "--entrypoint",
        type=Path,
        help="required with --dir; path relative to --dir",
    )
    args = ap.parse_args()

    if args.dir and not args.entrypoint:
        ap.error("--entrypoint is required with --dir")
    if args.file and args.entrypoint:
        ap.error("--entrypoint is only valid with --dir")

    game_bsexp = parser(args.file, args.dir, args.entrypoint)

    print(to_str(game_bsexp))


if __name__ == "__main__":
    main()
