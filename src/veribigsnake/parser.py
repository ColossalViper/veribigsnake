import argparse
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from .expression import (
    BinOp,
    Branch,
    BSExp,
    Card,
    Cond,
    Const,
    Fail,
    Flag,
    Not,
    Prim,
    Seq,
    Skip,
    Star,
    Test,
    to_str,
)
from .primitives import (
    DIALOGUE,
    PRIMITIVES_TO_KEEP,
)


@dataclass
class Command:
    """
    Dataclass for a command in a scene file

    It has a name and a list of arguments.
    """

    name: str
    args: list[str] = field(default_factory=list)


# TODO we might need a more abstract class than Command, to keep the conditions for {If {Goals and so on.


@dataclass
class ParsedScene:
    """
    Dataclass for parsed scene file contents
    """

    # TODO not necessary, just to have a placeholder for now
    content: str

    # List of the lines in the scene file
    commands: list[Command] = field(default_factory=list)


# TODO we might need to define a class for our regular expression that can be built from the parsed scenes. Our own data structure

# Regex for parser
DIALOGUE_RE = re.compile(r"^(?P<speaker>\w+)\s*:\s*(?P<text>.*)$")
CMD_RE = re.compile(r"^\+\s*(?P<command>\w+)\s*(?P<args>.*)$")


def parse_scene(file: Path) -> ParsedScene:
    """
    Parse a single file.

    This function should look like
    - bigsnake/Main.gdt line 215.
    - bigsnake/Main.gdt: parse_action in line 421.
    - bigsnake/Main.gdt: parse_condition in line 481 and parse_cond_rec in line 498.

    Should return a ParsedScene object for each file. We still need to decide what to put in it.
    """
    parsed = ParsedScene(content=file.read_text())
    # For every line in the file
    for lineno, line in enumerate(parsed.content.splitlines(), 1):
        line = line.strip()
        if m := CMD_RE.match(line):
            cmd_name = m["command"].lower()
            cmd_args = m["args"].split()
            parsed.commands.append(
                Command(
                    name=cmd_name,
                    args=cmd_args,
                )
            )
        elif line.startswith("#"):
            continue
        elif line.startswith(("{", "}")):
            # Read block until closing brace, but don't parse it yet
            # TODO
            pass
        elif m := DIALOGUE_RE.match(line):
            parsed.commands.append(
                Command(
                    name=DIALOGUE,
                    args=[m["speaker"], m["text"]],
                )
            )
        elif not line:
            # TODO
            continue
        else:
            print(f"Forgotten line {lineno} in {file}: {line}")
            # TODO there shouldnt be any forgotten lines, but for now we will just print them and continue.
            # TODO at the end this should be an error:
            # raise ValueError(f"Invalid line {lineno} in {file}: {line}")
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
