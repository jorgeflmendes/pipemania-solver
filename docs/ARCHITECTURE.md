# PipeMania Solver Architecture

This document describes the maintained solver package and its boundaries with
the assignment-compatible entrypoints and optional visualizer.

## Solver Flow

```mermaid
sequenceDiagram
    participant CLI as pipe.py / CLI
    participant Parser
    participant Board
    participant Problem
    participant Search

    CLI->>Parser: standard-input board text
    Parser-->>CLI: token grid
    CLI->>Board: initialize piece domains
    Board->>Board: apply boundary and adjacency constraints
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
deterministic domain constraints.

## Component Responsibilities

| Component | Responsibility | Boundary |
| --- | --- | --- |
| `pipe.py` | Assignment-compatible entrypoint | Delegates to package code |
| `pipemania/cli.py` | Input parsing orchestration and output formatting | Does not own search rules |
| `pipemania/board.py` | Grid state, piece domains, adjacency, propagation, solved-state checks | Does not parse stdin |
| `pipemania/problem.py` | Adapter between board states and generic search | Does not implement board constraints |
| `search.py` | Course-provided search utilities | Preserved as support code |
| `visualizer/` | Optional rendering and preprocessing diagnostics | Not required for solver correctness |

## Domain Model

```mermaid
flowchart TB
    BOARD["Board"] --> CELLS["Cells"]
    CELLS --> PIECE["Piece family<br/>F / B / V / L"]
    PIECE --> DOMAIN["Allowed orientations"]
    DOMAIN --> CONSTRAINTS["Boundary and neighbor constraints"]
    CONSTRAINTS --> FIXED["Fixed orientation or unresolved domain"]
```

The core invariant is that every remaining orientation in a cell domain must be
compatible with the board boundary and with any neighboring fixed decisions.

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

Search should only branch on unresolved domains. Deterministic propagation
remains the first tool for pruning invalid states.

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
regression suite remains text-based and independent from image rendering.

## Architectural Constraints

- Boards follow the original square-grid assignment format.
- `search.py` and related support files are retained for compatibility.
- Search performance depends on how aggressively propagation resolves domains
  before branching.
- The visualizer is a diagnostic surface, not a dependency of the solver core.
