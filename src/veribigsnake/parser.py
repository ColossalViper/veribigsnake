from __future__ import annotations

import argparse
from pathlib import Path
from pprint import pprint

from .expression import BSExp, simplify, to_str
from .game_regex import build_regex
from .scene import parse_condition, parse_scene  # noqa: F401  (re-exported for tests)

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
        for scene_file in dir.glob("*.txt"):
            parsing_output[scene_file] = parse_scene(scene_file)

    # DEBUG
    print("ParsedScene object:")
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
        print("-" * 20)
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
