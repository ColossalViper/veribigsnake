"""Reachable CLI: game dir + scene name -> reachable scenes (--dir --entrypoint)."""

from __future__ import annotations

import argparse
from pathlib import Path

from .parser import parser
from .relation import get_scene, relational_semantic


def main():
    ap = argparse.ArgumentParser()
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--dir", type=Path)
    ap.add_argument(
        "--entrypoint",
        type=Path,
        help="the initial scene from which to map the possible endpoints",
    )
    args = ap.parse_args()

    if not args.entrypoint:
        ap.error("--entrypoint is required")
    if not args.dir:
        ap.error("--dir is required")

    to_check = [args.entrypoint]
    reach_list = []
    while len(to_check) > 0:
        checking = to_check.pop()
        game_bsexp = parser(args.dir / checking, None, None)
        relations = relational_semantic(game_bsexp)

        for r in relations:
            scene = get_scene(r)
            if scene != "" and not scene in reach_list:
                reach_list.append(scene)
                to_check.append(Path(scene + ".txt"))

    print(
        "\n######### From scene",
        args.entrypoint,
        "here are all the scenes that can never be reached:",
    )

    for f in args.dir.glob("*.txt"):
        scene_name = str(f).removesuffix(".txt").removeprefix(str(args.dir) + "/")
        if not scene_name in reach_list:
            print(scene_name)


if __name__ == "__main__":
    main()
