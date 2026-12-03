# Parser

The parser converts Big Snake scene files into a Big Snake expression (`BSExp`).


## How to run

```bash
# Parse one scene:
uv run veribigsnake-parser --file <scene.txt>

# Parse a directory of scenes and build the whole-game expression:
uv run veribigsnake-parser --dir <scenes_dir> --entrypoint <first_scene.txt>
```

Example to run on the tutorial scenes:

```bash
uv run veribigsnake-parser --dir bigsnake/tutorial/scenes/ --entrypoint start.txt

uv run veribigsnake-parser --dir bigsnake/parsing_examples/scenes/ --entrypoint 0.txt
```

With `--dir`, the entrypoint is the scene played first. It must be specified relative to the scenes directory.

Only `*.txt` files directly inside the directory are parsed. Subdirectories are not included.

With `--file`, the parser prints the scene nodes followed by the scene BSExp.

With `--dir`, the parser prints the nodes and goals for each parsed scene, followed by the whole-game BSExp.

## Modules

| File | What |
| --- | --- |
| [`parser.py`](../../src/veribigsnake/parser.py) | Parser CLI: scene file -> scene `BSExp` (`--file`), scenes dir -> whole game `BSExp` (`--dir`) |
| [`scene.py`](../../src/veribigsnake/scene.py) | Phase 1: scene file -> `ParsedScene` (`SceneNode` tree + goals) |
| [`conditions.py`](../../src/veribigsnake/conditions.py) | Condition text (`{If ...`, `{Condition ...}`) -> `Cond` |
| [`game_regex.py`](../../src/veribigsnake/game_regex.py) | Phase 2: `ParsedScene`s -> `BSExp` (single scene, and whole game) |
| [`expression.py`](../../src/veribigsnake/expression.py) | `Cond` and `BSExp` dataclasses, KAT macros, `to_str` and `simplify` (phase 3) |
| [`primitives.py`](../../src/veribigsnake/primitives.py) | Game command names + `PRIMITIVES_TO_KEEP` (commands kept in the `BSExp`) |

## Parser phases

1. **Parse File/Scenes** [function `parse_scene`](../../src/veribigsnake/scene.py)
   - Take every individual file in a directory (all scenes) and parse them individually
   - Blank lines and `#` comments are dropped
   - Each line is one of:
     - `+Command args` -> `Command(name, args)` (name lowercased)
     - `Speaker: text` -> `Command("dialogue", [speaker, text])`
     - `{Kind args` -> block, closed by `}`
   - Blocks:
     - `{If cond` ... `}` + optional `{Else` ... `}` -> `IfBlock(condition, then_branch, else_branch)`
     - `{Rand a` ... `{Rand b` ... `{EndRand` -> `RandBlock([RandBranch(args, body), ...])`
     - `{Goal id` + description + `{Condition cond}` + `{Success` cmds `}` `}` -> `Goal(id, description, condition, success)`
     - `{Actions` ... `}` -> its commands inlined
     - `{EndText` -> ignored
   - Output `ParsedScene`:
     - `content`: raw file text
     - `nodes`: tree of `Command | IfBlock | RandBlock | Goal` (goals kept in place)
     - `goals`: flat list of all `Goal`s in the scene
   - Conditions (`parse_condition`): atoms replaced by placeholders, then parsed with Python `ast` (normal precedence)
     - `flag:x` -> `Flag`, `wood` / `0:wood` -> `Card`, `deck:1` -> `DeckCard`, `&noise` -> `Noise`, `true`/numbers -> `Const`
     - `and or not + - * / % == != < <= > >= rand` -> `BinOp` / `Not`
2. **Generate Regular Expression** [functions `build_scene_regex`, `build_regex`](../../src/veribigsnake/game_regex.py)

   - Take the parsed scenes (output previous phase) and construct a full Big Snake game Regular Expression (`BSExp`).
   - Each scene -> `BSExp` (`build_scene_regex`, also used alone by `--file`):
     - `Command` -> `Prim(name, args)`, only if in `PRIMITIVES_TO_KEEP` (else skipped)
     - `IfBlock` -> `IfElse` (`[c] ; p + [not c] ; q`)
     - `RandBlock` -> `Branch` of its branches (`+`)
     - `Goal` -> appended to `goals` list, **not in the regex yet (TODO)**
   - Then assemble the game (`build_regex`, see output below)
3. **Simplify the regular expression** — [`simplify`](../../src/veribigsnake/expression.py)
   - Remove unnecessary `Skip` and `Fail` expressions.
   - Flatten nested sequences and branches.
   - Remove duplicate branch alternatives.
   - Simplify empty or single-item sequences and branches.
   - Simplify nested stars.

## BSExp

- `Cond`: `Flag | Card | DeckCard | Noise | Const | BinOp | Not`
- `BSExp`: `Skip (1) | Fail (0) | Prim | Test ([c]) | Seq (;) | Branch (+) | Star (*)`
- Macros: `If`, `IfElse`, `While` (`([c] ; p)* ; [not c]`)

## Parser output (the Regular Expression)

What `build_regex` currently builds:

```text
scene_0; # Entrypoint scene
while not flag(game_is_done):
    # Player plays
    swap(d, y, z) + ...;     # any deck d (0-3), top cards y < z (0-2)
    play(0); play(1); play(2); play(3);
    draw;
    # Any scene can play if its flag is set
    [flag(scene_1_can_play)] ; scene_1
    + [flag(scene_2_can_play)] ; scene_2
    # ...
end;
```

TODO (planned):

```text
    # Conditions that lead to: the scene that creates goal_Y, the goal_Y is completed, the goal_Y has not been completed before
    + [cond_scene_goal_a and cond_goal_a and not finished_goal_a] ; goal_a
    # ...
```
