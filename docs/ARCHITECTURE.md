# PipeMania Solver Architecture

This document describes the maintained solver package and its boundaries with
the assignment-compatible entrypoints and optional visualizer.

## Solver Flow

```mermaid
sequenceDiagram
    participant CLI as python -m pipemania / CLI
    participant Parser
    participant Board
    participant Problem
    participant Search

    CLI->>Parser: standard-input board text
    Parser-->>CLI: token grid
    CLI->>Board: initialize piece domains
    Board->>Board: apply local constraints and AC-3 domain consistency
    alt solved by propagation
        Board-->>CLI: solved orientation grid
    else unresolved domains remain
        CLI->>Problem: wrap board as search problem
        Problem->>Search: initial state and successor function
        Search-->>Problem: solution state
        Problem-->>CLI: solved board
    end
    CLI-->>CLI: print canonical assignment output
```

Propagation is attempted before branching so the search space is reduced by
deterministic domain constraints. The local phase applies boundaries and fixed
neighbors; AC-3 then removes an orientation whenever the adjacent cell has no
remaining orientation that can agree with it across their shared edge.

## Component Responsibilities

| Component | Responsibility | Boundary |
| --- | --- | --- |
| `pipemania/__main__.py` | Module entrypoint | Delegates to the package CLI |
| `pipemania/cli.py` | Input parsing orchestration and output formatting | Does not own search rules |
| `pipemania/constants.py` | Named domain vocabulary: pieces, orientations, directions, statuses and edge maps | Readable source of truth for puzzle rules |
| `pipemania/lookups.py` | Dense indexes derived from the named rules | Execution detail; contains no independently maintained rules |
| `pipemania/logic.py` | Parsing, formatting and domain-mask operations | No mutable board state |
| `pipemania/board.py` | Grid state, piece domains, adjacency and propagation | Does not perform solved-board graph validation |
| `pipemania/problem.py` | Search adapter and solved-board graph validation | Does not implement local board constraints |
| `support/` | Course-provided search and utility modules | Preserved as compatibility code |
| `visualizer/` | Optional rendering and preprocessing diagnostics | Not required for solver correctness |

## Domain Model

```mermaid
flowchart TB
    BOARD["Board"] --> CELLS["Cells"]
    CELLS --> PIECE["Piece family<br/>F / B / V / L"]
    PIECE --> DOMAIN["Allowed concrete orientations"]
    DOMAIN --> CONSTRAINTS["Boundary, fixed-neighbor, and AC-3 constraints"]
    CONSTRAINTS --> FIXED["Fixed orientation or unresolved domain"]
```

The core invariant is that every remaining orientation in a cell domain must be
compatible with the board boundary and with any neighboring fixed decisions.
After AC-3, every remaining orientation also has support in every adjacent
cell's domain. Domains encode all six concrete orientations: four cardinal
rotations plus horizontal and vertical straight pieces. The compact tensor is
an implementation detail; its four fields are named by `CellField` in
`pipemania/constants.py`.

## Preprocessing Pipeline

1. Restrict border cells so no orientation can open outside the board.
2. Propagate required and forbidden edges from fixed neighbors until stable.
3. Apply AC-3 across each shared edge until every remaining orientation has a
   compatible neighbor orientation.
4. Abort immediately when a domain becomes empty; otherwise branch only on
   the remaining unresolved domains.
5. Validate the final fully oriented board and emit the canonical solution.

![AC-3 preprocessing of the 15x15 fixture](assets/preprocessing-ac3-15x15.png)

## Rules and Execution Indexes

`OPEN_EDGES_BY_TYPE_AND_ORIENTATION` is deliberately a nested mapping keyed by
`PieceType` and `Orientation`. It is the place to inspect or change the puzzle
rules. `pipemania/lookups.py` derives NumPy arrays from that mapping only to
keep inner propagation steps fast; those arrays are never manually maintained.

## Search Boundary

```mermaid
flowchart LR
    STATE["Board state"] --> SELECT["Select unresolved cell"]
    SELECT --> BRANCH["Try candidate orientation"]
    BRANCH --> PROP["Re-run propagation"]
    PROP --> VALID{"Contradiction?"}
    VALID -- "yes" --> PRUNE["Prune branch"]
    VALID -- "no" --> NEXT["Next search state"]
```

Search should only branch on unresolved domains. Deterministic propagation and
empty-domain detection remain the first tools for pruning invalid states.

## Diagnostics Boundary

```mermaid
flowchart LR
    FIXTURES["Regression fixtures"] --> TESTS["pytest suite"]
    TESTS --> SOLVER["Solver package"]
    SOLVER --> OUTPUTS["Expected textual outputs"]

    SOLVER --> SNAPSHOTS["Optional board snapshots"]
    SNAPSHOTS --> VIS["Visualizer"]
```

The visualizer is useful for understanding preprocessing behavior, but the
regression suite remains text-based and independent from image rendering. The
versioned screenshots in `docs/assets/` are generated by
`scripts/generate_docs_images.py` from a tracked fixture.

## Quality Gates

The maintained Python code is checked with Ruff for syntax errors, unused
imports, import order, modern Python constructs, and common bug patterns. Ruff
also enforces a consistent 88-character formatting style. The course-provided
`support/search.py` and `support/utils.py` files are intentionally outside these checks so the
compatibility layer remains unmodified.

The CI workflow installs the `dev` dependency group and runs, in order:

1. `python -m ruff check .`
2. `python -m ruff format --check .`
3. `python -m pytest`

## Architectural Constraints

- Boards follow the original square-grid assignment format.
- `support/` contains the course support files retained for compatibility.
- Search performance depends on how aggressively propagation resolves domains
  before branching; AC-3 is implemented using precomputed bit-domain masks so
  that its inner edge checks do not loop over Python orientation objects.
- The visualizer is a diagnostic surface, not a dependency of the solver core.
