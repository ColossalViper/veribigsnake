import argparse
import re
from dataclasses import dataclass, field
from pathlib import Path

# TODO We want to give a name to all the primitives (either here or in parser)
# PRIMITIVES =

# TODO We want to define a set of primitives (game commands) we are interested on. The rest of them we can ignore when building the regular expression.
PRIMITIVES_TO_KEEP = {
    "newscene",
    "cardAdd",
    "cardRemove",
    "setFlag",
    # "changeBack" We will not look at this one probably
    "dialogue",  # TODO we will need to parse dialogue lines into a primitive like dialogue(speaker, text) or something like that
}


@dataclass
class ParsedScene:
    """Dataclass for parsed scene file contents"""

    # TODO not necessary, just to have a placeholder for now
    content: str

    # TODO we might not need this field anymore since we are going to parse all scenes independently and then build the regular expression from all of them with the conditions
    next_scenes: list[str] = field(default_factory=list)

    # TODO what else? Regular expression with the primitives


# TODO we might need to define a class for our regular expression that can be built from the parsed scenes. Our own data structure


DIALOGUE_RE = re.compile(r"^(?P<speaker>\w+)\s*:\s*(?P<text>.*)$")
CMD_RE = re.compile(r"^\+\s*(?P<command>\w+)\s*(?P<args>.*)$")
CMD_NEWSCENE = "newscene"


def parse(file: Path) -> ParsedScene:
    """
    Parse a single file.

    This function should look like bigsnake/Main.gdt line 215.

    Should return a ParsedScene object for each file. We still need to decide what to put in it.
    """
    parsed = ParsedScene(content=file.read_text())
    # For every line in the file
    for lineno, line in enumerate(parsed.content.splitlines(), 1):
        line = line.strip()
        if m := CMD_RE.match(line):
            cmd_name = m["command"].lower()
            cmd_args = m["args"]
            if cmd_name == CMD_NEWSCENE:
                parsed.next_scenes.append(cmd_args)
        elif line.startswith("#"):
            continue
        elif line.startswith(("{", "}")):
            # Read block until closing brace, but don't parse it yet
            # TODO
            pass
        elif not line:
            # TODO
            continue
        elif m := DIALOGUE_RE.match(line):
            # TODO
            pass
        else:
            raise ValueError(f"Invalid line {lineno} in {file}: {line}")
    return parsed


def parser(
    file: Path | None = None,
    dir: Path | None = None,
    entrypoint: Path | None = None,
) -> dict[Path, ParsedScene]:
    """
    Parse a single file, or every scene reachable from entrypoint (relative to dir).
    """

    parsing_output = {}

    if file:
        parsing_output[file] = parse(file)
        return parsing_output

    assert dir and entrypoint, "pass file, or dir and entrypoint"

    entrypoint_path = dir / entrypoint
    if not entrypoint_path.is_file():
        raise ValueError(f"entrypoint {entrypoint} is not a file in {dir}")

    # Parse all scenes in dir
    # TODO this is for now. After parsing all the scenes we should build the regular expression, maybe in a next block using the parsing_output
    for scene_file in dir.glob("*.txt"):
        parsing_output[scene_file] = parse(scene_file)

    # TODO build regular expresion

    return parsing_output  # TODO should return regex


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

    parsing_output = parser(args.file, args.dir, args.entrypoint)

    print(parsing_output.keys())


if __name__ == "__main__":
    main()
