"""Parser CLI: scene file -> scene BSExp (--file), scenes dir -> whole game BSExp (--dir)."""

from __future__ import annotations

import argparse
from pathlib import Path
from pprint import pprint

from .expression import BSExp, simplify, to_str
from .game_regex import build_regex, build_scene_regex
from .scene import parse_scene


def parser(
    file: Path | None = None,
    dir: Path | None = None,
    entrypoint: Path | None = None,
) -> BSExp:
    """
    Parse a single file into its scene BSExp, or every scene in dir into the
    whole game BSExp (entrypoint relative to dir).
    """

    # Single file: only the scene regex
    if file:
        parsed_scene = parse_scene(file)
        pprint(parsed_scene.nodes)
        return simplify(build_scene_regex(parsed_scene.nodes))

    assert dir and entrypoint, "pass file, or dir and entrypoint"

    entrypoint_path = dir / entrypoint
    if not entrypoint_path.is_file():
        raise ValueError(f"entrypoint {entrypoint} is not a file in {dir}")

    # Parsing Phase 1 - Parse all the scenes in dir
    parsing_output = {
        scene_file: parse_scene(scene_file) for scene_file in dir.glob("*.txt")
    }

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
    game_bsexp = simplify(game_bsexp)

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
