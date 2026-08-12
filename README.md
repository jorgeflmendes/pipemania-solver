# PipeMania Solver

> A constraint-propagation and state-space search solver with regression tests and visual diagnostics.

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![CI](https://github.com/jorgeflmendes/pipemania-solver/actions/workflows/tests.yml/badge.svg)](https://github.com/jorgeflmendes/pipemania-solver/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

PipeMania Solver models the Pipe Mania puzzle as a search problem. Local
constraints and AC-3 domain consistency eliminate impossible orientations
before branching, while compact board and problem abstractions keep the search
logic testable and separate from the command-line interface.

![AC-3 preprocessing pipeline](docs/assets/preprocessing-ac3-15x15.png)

## Overview

Given a square grid of pipe pieces, the solver rotates every piece so adjacent
endpoints connect, no pipe exits the board, and the resulting network is
leak-free. The implementation prioritizes deterministic preprocessing before
state-space search to reduce the number of branches explored.

The project demonstrates problem formulation, domain-specific constraint
reasoning, search integration, regression testing, and reproducible visual
diagnostics.

## Academic Context

This project was developed as part of the **Artificial Intelligence** course
unit at **Instituto Superior Técnico, University of Lisbon**.

This project explores search algorithms, state-space modelling, heuristic
reasoning, and automated puzzle solving.

## Key Features

- Full orientation domains, including horizontal and vertical straight pieces
- Boundary, fixed-neighbor, and AC-3 adjacency consistency propagation
- State-space search over unresolved orientations
- Immediate empty-domain contradiction pruning
- Compatibility CLI for standard-input assignment fixtures
- Automated regression tests
- Optional board visualizer and preprocessing diagnostics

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

`pipemania/constants.py` is the readable source of truth for piece rules;
`pipemania/lookups.py` derives dense execution indexes from those rules;
`pipemania/board.py` owns mutable state and propagation; and
`pipemania/problem.py` owns search and final graph validation.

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
|   |-- constants.py        # Named puzzle vocabulary and piece rules
|   |-- lookups.py          # Generated runtime indexes
|   |-- logic.py            # Parsing and pure domain helpers
|   |-- board.py            # Mutable board and propagation
|   `-- problem.py          # Search and final validation
|-- tests/
|   |-- fixtures/          # Reference input/output cases
|   `-- test_solver.py     # Regression suite
|-- visualizer/            # Optional board renderer and image assets
|-- support/               # Course-provided compatibility modules
|-- scripts/               # Tests and documentation-image generator
|-- docs/assets/           # Documentation images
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
python -m pipemania < tests/fixtures/inputs/test-01.txt
```

Each cell uses a two-character piece/orientation token. The supported piece
families are lock (`F`), junction (`B`), turn (`V`), and straight (`L`).

After installation, the equivalent command is `pipemania`.

## Running Tests

```bash
python -m pytest
# Equivalent helper for Unix-like shells:
./scripts/test.sh
```

## Code Quality

The maintained solver code is formatted and checked with Ruff. Course support
files (`support/search.py` and `support/utils.py`) are deliberately excluded because they are
kept unchanged for assignment compatibility.

```bash
python -m ruff check .
python -m ruff format --check .
```

Apply automatic safe lint fixes and formatting with:

```bash
python -m ruff check . --fix
python -m ruff format .
```

GitHub Actions runs linting, formatting checks, and the regression suite on
supported Python versions.

## Demo

The visualizer uses green for fixed pieces, amber for constrained domains, and
dark placeholders for unresolved pieces. The pipeline image above is generated
from `test-15x15`: AC-3 reduces the remaining ambiguous cells from 25 to 3,
then search resolves the remaining decisions.

| Input | Solved |
| --- | --- |
| ![15x15 input](docs/assets/input-15x15-ac3.png) | ![15x15 solution](docs/assets/solved-15x15-ac3.png) |

Regenerate the documentation images with the optional visualizer dependencies:

```bash
python -m pip install matplotlib pillow
python -m scripts.generate_docs_images
```

## Limitations

- Instances follow the original assignment's square-board assumptions.
- The current implementation is optimized for the supplied puzzle format.
- Search performance depends strongly on the amount of domain pruning achieved
  before branching.
- `support/search.py` and `support/utils.py` are preserved course support files.

## Roadmap

- Publish runtime and expanded-node benchmarks by board size
- Add property-based tests for generated valid boards
- Expose solver statistics through the CLI
- Add runtime and peak-memory benchmarks to the public report

## License

Licensed under the [MIT License](LICENSE). Course-provided support files remain
subject to their original terms.
