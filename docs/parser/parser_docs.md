# Parser

## How to run

Example to run on the tutorial scenes:

```bash
uv run veribigsnake-parser --dir bigsnake/tutorial/scenes/ --entrypoint start.txt
```

The entrypoint is not so important about

## Parser phases

1. **Parse File/Scenes** [function `parse_scene`](../../src/veribigsnake/parser.py)
   - Take every individual file in a directory (all scenes) and parse them individually
   - Each file/scene parsed by `parsed_scene` outputs a data structure `ParsedScene` with all the relevant information from the file:
     - all the primitives
     - all the conditionals and control flow stuff commands `{If`, `{Else`, `{Rand` and those...
     - `{Goal`s probably should go in a different field of
   - The outputted data structure should be good to continue in next step
2. **Generate Regular Expression**
   - Take the parsed scenes (output previous scene) and construct a full Big Snake game Regular Expression (`BSExp`).
   - ...

## Parser output (the Regular Expression)

A regular expression with

```python
scene_0; # Initial scene
while not finished:
    # Conditions that lead to scene_X being played
    if cond_scene_1:
        scene_1
    elif cond_scene_2:
        scene_2
    # ...
    # Conditions that lead to: the scene that creates goal_Y, the goal_Y is completed, the goal_Y has not been completed before 
    elif cond_scene_goal_a and cond_goal_a and (not finished_goal_a )
        goal_a
    # ...
    # TODO what else?
end;
```
