<h1 align="center">PipeMania Solver</h1>

<p align="center">
  <strong>Constraint-propagation and state-space search solver for Pipe Mania puzzles.</strong>
</p>

<p align="center">
  Combines boundary rules, AC-3 domain consistency, contradiction pruning, pytest regression fixtures, and visual board diagnostics.
</p>

<p align="center">
  <a href="https://github.com/jorgeflmendes/pipemania-solver/actions/workflows/tests.yml"><img src="https://github.com/jorgeflmendes/pipemania-solver/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-0D9488" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-20201D" alt="Python 3.10 or newer">
  <img src="https://img.shields.io/badge/Method-AC--3%20%2B%20Search-20201D" alt="AC-3 and state-space search">
</p>

<p align="center">
  <a href="#overview">Overview</a> Â·
  <a href="#architecture">Architecture</a> Â·
  <a href="#getting-started">Getting started</a> Â·
  <a href="#running-tests">Tests</a> Â·
  <a href="#demo">Visual diagnostics</a>
</p>

<p align="center">
  <img src="docs/assets/preprocessing-ac3-15x15.png" alt="AC-3 preprocessing pipeline" width="100%">
</p>

## Overview

Given a square grid of pipe pieces, PipeMania Solver rotates every piece so adjacent endpoints connect, no pipe exits the board, and the resulting network is leak-free. Deterministic local propagation and AC-3 arc consistency prune impossible orientations before state-space search branches on remaining ambiguous cells.

## Key features

- Full orientation domains across lock (`F`), junction (`B`), turn (`V`), and straight (`L`) pieces
- Boundary, fixed-neighbor, and AC-3 adjacency consistency propagation
- Immediate empty-domain contradiction pruning during search
- Compatibility CLI accepting standard-input puzzle fixtures
- Automated pytest regression suite and Ruff checks in CI
- Optional matplotlib/Pillow visualizer and preprocessing diagnostics

## Architecture

```mermaid
flowchart LR
    INPUT["Input board"] --> PARSE["Parser / CLI"]
    PARSE --> BOARD["Board domain model"]
    BOARD --> PROP["Local propagation + AC-3"]
    PROP --> SOLVED{"Solved?"}
    SOLVED -- "yes" --> OUTPUT["Canonical output"]
    SOLVED -- "no" --> SEARCH["State-space search"]
    SEARCH --> PROP

    BOARD --> VIS["Optional visualizer"]
```

`pipemania/constants.py` defines piece rules, `pipemania/lookups.py` derives dense runtime tables, `pipemania/board.py` owns mutable state and propagation, and `pipemania/problem.py` owns search and final graph validation. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for details.

## Repository structure

```text
.
|-- pipemania/             # Solver package (constants, lookups, logic, board, problem)
|-- tests/
|   |-- fixtures/          # Reference input/output cases
|   `-- test_solver.py     # Regression suite
|-- visualizer/            # Optional board renderer and image assets
|-- support/               # Course-provided compatibility modules
|-- scripts/               # Tests and documentation-image generator
|-- docs/assets/           # Documentation images
`-- pyproject.toml
```

## Getting started

```bash
git clone https://github.com/jorgeflmendes/pipemania-solver.git
cd pipemania-solver
python -m pip install -e ".[dev]"
```

Run the solver against a fixture:

```bash
python -m pipemania < tests/fixtures/inputs/test-01.txt
# Or via the installed console entrypoint:
pipemania < tests/fixtures/inputs/test-01.txt
```

## Running tests

```bash
python -m pytest
python -m ruff check .
python -m ruff format --check .
```

`support/search.py` and `support/utils.py` are excluded from Ruff formatting to stay unchanged for assignment compatibility. GitHub Actions runs linting, formatting checks, and the pytest regression suite on Python 3.10 and 3.12.

## Demo

The visualizer uses green for fixed pieces, amber for constrained domains, and dark placeholders for unresolved cells. On `test-15x15`, AC-3 reduces ambiguous cells from 25 to 3 before search resolves the rest:

| Input | Solved |
| --- | --- |
| ![15x15 input](docs/assets/input-15x15-ac3.png) | ![15x15 solution](docs/assets/solved-15x15-ac3.png) |

Regenerate the images with:

```bash
python -m pip install matplotlib pillow
python -m scripts.generate_docs_images
```

## Limitations

- Assumes square puzzle grids following the original input token format.
- Search time depends on how much domain pruning AC-3 achieves before branching.
- `support/search.py` and `support/utils.py` are preserved course support modules.

## Project origins

Developed for the **Artificial Intelligence** course at Instituto Superior TÃ©cnico, University of Lisbon.

## License

Licensed under the [MIT License](LICENSE). Course-provided support files remain subject to their original terms.
