# veribigsnake

VeriBigSnake is a formal-verification tool for games created with the Big Snake Engine, a custom language for card-based visual novels. It models supported game instructions to analyze scene reachability and verify narrative-ordering properties across possible playthroughs.

- [Project guide](docs/ProjectGuide.pdf)
- [Project proposal](docs/proposal/BS_Prelim_Logic_Project_Proposal.pdf)
- [Parser docs](docs/parser/parser_docs.md)

## Repo structure

```text
.
├── src/veribigsnake/    # Main Python package
│   └── Python modules   # Scene parsing and BSExp generation
├── tests/               # pytest tests
├── .github/workflows/   # CI: format check, lint, tests on every push/PR
├── docs/                # Documentation about project and code
├── bigsnake/tutorial/   # BigSnake tutorial scenes, decks and images
├── ceptre-test/         # Ceptre Linux binary + tutorial (git submodule)
├── pyproject.toml       # Project config and dependencies (managed by uv)
└── uv.lock              # Locked dependency versions (commit it, don't edit by hand)
```

## Setup

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/). Python 3.12 is pinned in `.python-version`; uv installs it if missing.

```sh
git clone --recurse-submodules <repo-url>
uv sync
```

No need to activate the venv: `uv run <cmd>` runs inside it. To activate anyway: `source .venv/bin/activate`.

## Common commands

```sh
uv run veribigsnake        # run main
uv run veribigsnake-parser # run parser main
uv run pytest              # run tests
uv run ruff format         # format code
uv run ruff check --fix    # lint (and autofix)
```

## Run the parser

See [parser docs](docs/parser/parser_docs.md).

```sh
uv run veribigsnake-parser --dir <scenes_dir> --entrypoint <first_scene.txt>
uv run veribigsnake-parser --file <scene.txt>
# e.g.
uv run veribigsnake-parser --dir bigsnake/tutorial/scenes/ --entrypoint start.txt
```

## Dependencies

```sh
uv add <pkg>               # runtime dependency
uv add --dev <pkg>         # dev-only dependency
uv remove <pkg>
```

Always commit `pyproject.toml` and `uv.lock` together. After pulling, run `uv sync`.

## Before pushing

Run `uv run ruff format && uv run ruff check && uv run pytest`.
