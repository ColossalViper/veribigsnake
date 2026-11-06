import argparse
import re
from dataclasses import dataclass, field
from pathlib import Path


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

# TODO {If
# TODO {Else
# TODO {Rand

# TODO {Goal : for later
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


# TODO we can ignore those files/scenes that are never accessed from the entrypoint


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
        parsing_output[file] = parse_scene(file)
        return parsing_output

    assert dir and entrypoint, "pass file, or dir and entrypoint"

    entrypoint_path = dir / entrypoint
    if not entrypoint_path.is_file():
        raise ValueError(f"entrypoint {entrypoint} is not a file in {dir}")

    # Parse all scenes in dir
    # TODO this is for now. After parsing all the scenes we should build the regular expression, maybe in a next block using the parsing_output
    for scene_file in dir.glob("*.txt"):
        parsing_output[scene_file] = parse_scene(scene_file)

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

    for file, parsed_f in parsing_output.items():
        print(f"Parsed {file}:")
        for cmd in parsed_f.commands:
            print(f"  {cmd.name} {' '.join(cmd.args)}")


if __name__ == "__main__":
    main()
