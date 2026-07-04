# PipeMania Solver

> A constraint-propagation and state-space search solver with regression tests and visual diagnostics.

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![CI](https://github.com/jorgeflmendes/pipemania-solver/actions/workflows/tests.yml/badge.svg)](https://github.com/jorgeflmendes/pipemania-solver/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

PipeMania Solver models the Pipe Mania puzzle as a search problem. Constraint
propagation eliminates impossible orientations before branching, while compact
board and problem abstractions keep the search logic testable and separate
from the command-line interface.

![10x10 preprocessing pipeline](media/showcase/demo-preprocessing-pipeline-10x10.png)

## Overview

Given a square grid of pipe pieces, the solver rotates every piece so adjacent
endpoints connect, no pipe exits the board, and the resulting network is
leak-free. The implementation prioritizes deterministic preprocessing before
state-space search to reduce the number of branches explored.

The project demonstrates problem formulation, domain-specific constraint
reasoning, search integration, regression testing, and visual debugging.

## Academic Context

This project was developed as part of the **Artificial Intelligence** course
unit at **Instituto Superior Técnico, University of Lisbon**.

This project explores search algorithms, state-space modelling, heuristic
reasoning, and automated puzzle solving.

## Key Features

- Board-domain constraint propagation
- State-space search over unresolved orientations
- Boundary and adjacency consistency checks
- Compatibility CLI for standard-input assignment fixtures
- Automated regression tests
- Optional board visualizer and preprocessing diagnostics

## Architecture

```mermaid
flowchart LR
    INPUT["Input board"] --> PARSE["Parser / CLI"]
    PARSE --> BOARD["Board domain model"]
    BOARD --> PROP["Constraint propagation"]
    PROP --> SOLVED{"Solved?"}
    SOLVED -- "yes" --> OUTPUT["Canonical output"]
    SOLVED -- "no" --> SEARCH["State-space search"]
    SEARCH --> PROP

    BOARD --> VIS["Optional visualizer"]
```

`pipemania/board.py` owns board state and propagation,
`pipemania/problem.py` integrates the domain with search, and
`pipemania/cli.py` handles input and output.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the solver flow, domain
model, search boundary, and diagnostics surface.

## Tech Stack

- Python 3.10+
- NumPy
- pytest
- GitHub Actions

## Repository Structure

```text
.
|-- pipemania/             # Solver package
|-- tests/
|   |-- fixtures/          # Reference input/output cases
|   `-- test_solver.py     # Regression suite
|-- visualizer/            # Optional board rendering
|-- media/showcase/        # README visuals
|-- pipe.py                # Compatibility entrypoint
|-- search.py              # Course-provided search utilities
`-- pyproject.toml
```

## Getting Started

```bash
git clone https://github.com/jorgeflmendes/pipemania-solver.git
cd pipemania-solver
python -m pip install -e ".[dev]"
```

Run the solver with a fixture:

```bash
python pipe.py < tests/fixtures/inputs/test-01.txt
```

Each cell uses a two-character piece/orientation token. The supported piece
families are lock (`F`), junction (`B`), turn (`V`), and straight (`L`).

## Running Tests

```bash
python -m pytest
```

GitHub Actions installs the package and runs the regression suite on supported
Python versions.

## Demo

The visualizer uses green for fixed decisions, amber for constrained pieces,
and dark placeholders for unresolved pieces.

| Input | Solved |
| --- | --- |
| ![15x15 input](media/showcase/demo-input-15x15.png) | ![15x15 solution](media/showcase/demo-solved-15x15.png) |

## Limitations

- Instances follow the original assignment's square-board assumptions.
- The current implementation is optimized for the supplied puzzle format.
- Search performance depends strongly on how much propagation resolves first.
- `search.py` and `utils.py` are preserved course support files.

## Roadmap

- Publish runtime and expanded-node benchmarks by board size
- Add property-based tests for generated valid boards
- Expose solver statistics through the CLI
- Package the visualizer as a reproducible demo command

## License

Licensed under the [MIT License](LICENSE). Course-provided support files remain
subject to their original terms.
