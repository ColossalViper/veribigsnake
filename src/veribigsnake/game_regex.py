"""Game regex building: SceneNode trees -> BSExp."""

from __future__ import annotations

from pathlib import Path

from .expression import Branch, BSExp, Flag, If, IfElse, Not, Prim, Seq, Skip, While
from .primitives import PRIMITIVES_TO_KEEP
from .scene import Command, IfBlock, ParsedScene, RandBlock, SceneNode, parse_condition

N_DECKS = 4
N_TOP_CARDS = 3


def build_scene_regex(nodes: list[SceneNode]) -> BSExp:
    regex = Skip()
    # TODO
    for cmd in nodes:
        if isinstance(cmd, Command):
            if cmd.name in PRIMITIVES_TO_KEEP:
                regex = Seq((regex, Prim(name=cmd.name, args=tuple(cmd.args))))
            else:
                print(f"Skipping command {cmd.name}")
        elif isinstance(cmd, IfBlock):
            then_regex = build_scene_regex(cmd.then_branch)
            else_regex = (
                build_scene_regex(cmd.else_branch) if cmd.else_branch else Skip()
            )
            cond = parse_condition(cmd.condition)
            regex = Seq(
                (
                    regex,
                    IfElse(cond=cond, then=then_regex, else_=else_regex),
                )
            )
        elif isinstance(cmd, RandBlock):
            branches_regex = []
            for branch in cmd.branches:
                branch_regex = build_scene_regex(branch.body)
                branches_regex.append(branch_regex)
            regex = Seq((regex, Branch(tuple(branches_regex))))
    return regex


def build_regex(parsed_scenes: dict[Path, ParsedScene], entrypoint: Path) -> BSExp:
    """
    Build a whole game BSExp regular expression from the parsed scenes.

    first_scene ;
    while not done:
        player_plays;
        (
            if scene_1_can_play then scene_1
            if scene_2_can_play then scene_2
            ...
        )

    """

    # Get all scenes BSExp
    scenes_bsexp = {}
    scenes_paths = set(parsed_scenes.keys())
    for scene_path in scenes_paths:
        scenes_bsexp[scene_path] = build_scene_regex(parsed_scenes[scene_path].nodes)

    # Scene 0 (always plays first)
    first_scene_bsexp = scenes_bsexp[entrypoint]

    # Scene Plays (Phase 1):
    # Any scene can be played if its flag "scene_X_can_play" is set
    scene_paths = tuple(scenes_paths)
    first_scene_path = scene_paths[0]
    all_scene_bsexp: BSExp = If(
        cond=Flag(f"scene_{first_scene_path.stem}_can_play"),
        then=scenes_bsexp[first_scene_path],
    )
    for scene_path in scene_paths[1:]:
        guarded_scene_bsexp = If(
            cond=Flag(f"scene_{scene_path.stem}_can_play"),
            then=scenes_bsexp[scene_path],
        )
        all_scene_bsexp = Branch((all_scene_bsexp, guarded_scene_bsexp))

    # TODO Add blanc scene (maybe not, its already one of the previous scenes)
    # TODO Add the conflict (maybe not, its already one of the previous scenes)

    # Player Plays (Phase 2):
    # - Swap: Branch of primitives "swap(x,y)" for every combination of x,y decks with decks being 0-3 (N_DECKS=4)
    # - Play: Sequence of primitives "play(x)" for every deck x (0-3)
    # - Draw: Primitive "draw" (new cards are drawn)
    swap_bsexp = Branch(
        tuple(
            Prim(name="swap", args=(str(x), str(y), str(z)))
            for x in range(N_DECKS)
            for y in range(N_TOP_CARDS)
            for z in range(N_TOP_CARDS)
            if y < z
        )
    )
    play_bsexp = Seq(tuple(Prim(name="play", args=(str(x),)) for x in range(N_DECKS)))
    draw_bsexp = Prim(name="draw", args=())
    player_plays_bsexp = Seq((swap_bsexp, play_bsexp, draw_bsexp))

    # End Game Condition
    done = Flag("game_is_done")
    not_done = Not(done)

    # TODO why scene 0 is not being parsed?
    game_bsexp = Seq(
        (
            first_scene_bsexp,
            While(
                not_done,
                Seq(
                    (
                        player_plays_bsexp,
                        all_scene_bsexp,
                    )
                ),
            ),
        ),
    )

    return game_bsexp
