# PipeMania Solver

[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-black.svg)](.github/workflows/workflow.yml)
[![NumPy](https://img.shields.io/badge/dependency-NumPy-013243.svg)](https://numpy.org/)

A Python implementation of the **Pipe Mania / Pipe Dream** solver developed for the **Artificial Intelligence course at Instituto Superior Tecnico (IST)**.

### Topics 
`artificial-intelligence`, `search-algorithms`, `constraint-satisfaction`, `python`, `numpy`, `pipe-mania`, `puzzle-solver`, `ist`

The project models the puzzle as a search problem and combines **constraint propagation**, **state-space search**, and **lightweight heuristics** to solve square instances from standard input and print a valid board configuration to standard output.

## Showcase

![10x10 Preprocessing Pipeline](media/showcase/demo-preprocessing-pipeline-10x10.png)

The preprocessing visualization uses:

- green tiles for fixed decisions;
- amber tiles for constrained but not yet fully fixed pieces;
- dark placeholders for still-unrestricted pieces.

![Input 15x15 Board](media/showcase/demo-input-15x15.png)

![Solved 15x15 Board](media/showcase/demo-solved-15x15.png)

## Overview

Given a square grid of pipe pieces, the solver must rotate each piece so that:

- all adjacent pipe endpoints are consistently connected;
- no pipe points outside the board;
- the final layout forms a leak-free valid solution.

Each instance is assumed to have a unique solution, matching the original assignment constraints.

## Highlights

- Modular package structure with solver logic split by responsibility
- Backward-compatible CLI via `python pipe.py`
- Reproducible reference test suite
- GitHub Actions CI ready for `push` and `pull_request`
- Clean English naming across code, tests, and documentation

## Repository Structure

```text
.
├── .github/workflows/        # Continuous integration
├── media/                    # README images
├── pipemania/
│   ├── board.py              # Board model and constraint propagation
│   ├── cli.py                # Command-line entrypoint
│   ├── constants.py          # Encoded piece and direction constants
│   ├── logic.py              # Orientation and conversion helpers
│   ├── problem.py            # Search problem and solver orchestration
│   └── __init__.py
├── tests/
│   ├── fixtures/             # Reference input/output regression data
│   └── test_solver.py        # Automated regression checks
├── visualizer/               # Optional board visualization utility
├── pipe.py                   # Compatibility wrapper
├── pyproject.toml            # Project metadata and test configuration
├── search.py                 # Course-provided search utilities
└── utils.py                  # Course-provided helper utilities
```

## Installation

```bash
python -m pip install -e .[dev]
```

If you only want the runtime dependency:

```bash
python -m pip install -e .
```

## Usage

Run the solver with an input file redirected to standard input:

```bash
python pipe.py < tests/fixtures/inputs/test-01.txt
```

Example input:

```text
FB VC
FC FC
```

Example output:

```text
VB VE
FC FC
```

## Input Format

Each cell is encoded as a two-character token:

- `F` for lock piece
- `B` for junction piece
- `V` for turn piece
- `L` for straight connection piece

Supported orientations:

- `C` up
- `B` down
- `E` left
- `D` right
- `H` horizontal
- `V` vertical

## Testing

Run the full regression suite:

```bash
python -m pytest
```

Or use the convenience script:

```bash
./tests.sh
```

## Visualizer

The repository includes an optional visualizer under [`visualizer/`](visualizer/) for rendering boards using the provided piece assets and generating showcase images for documentation.

## Notes

- `search.py` and `utils.py` are preserved as course support files.
- The main solver architecture was reorganized to isolate domain logic from the CLI entrypoint.
- The current strategy prioritizes strong preprocessing before branching to reduce the search space.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
