"""Shared domain vocabulary for the Pipe Mania solver.

The solver stores cells in a compact NumPy tensor, but this module is the
single readable source of truth for every code used in that representation.
"""

from __future__ import annotations

from enum import IntEnum

import numpy as np


class CellField(IntEnum):
    """Positions in the last axis of a board tensor."""

    PIECE_TYPE = 0
    ORIENTATION = 1
    STATUS = 2
    DOMAIN = 3


class CellStatus(IntEnum):
    """How much is currently known about a cell orientation."""

    UNRESOLVED = 0
    FIXED = 1
    CONSTRAINED = 2


class Orientation(IntEnum):
    """The orientation codes used by the assignment input/output format."""

    UP = 0
    DOWN = 1
    LEFT = 2
    RIGHT = 3
    HORIZONTAL = 4
    VERTICAL = 5


class PieceType(IntEnum):
    """The four pipe families encoded in a board cell."""

    LOCK = 6
    JUNCTION = 7
    TURN = 8
    CONNECTION = 9


class Direction(IntEnum):
    """Cardinal directions; their order also defines the edge-bit layout."""

    UP = 0
    LEFT = 1
    RIGHT = 2
    DOWN = 3


CARDINAL_DIRECTIONS = tuple(Direction)


CELL_ATTRIBUTE_COUNT = len(CellField)
MAX_PIECE_TYPE_CODE = max(PieceType)
MAX_ORIENTATION_CODE = max(Orientation)

CARDINAL_ORIENTATIONS = (
    Orientation.UP,
    Orientation.DOWN,
    Orientation.LEFT,
    Orientation.RIGHT,
)
UP_EDGE_BIT = 0b0001
LEFT_EDGE_BIT = 0b0010
RIGHT_EDGE_BIT = 0b0100
DOWN_EDGE_BIT = 0b1000

DIRECTION_STEP = {
    Direction.UP: (-1, 0),
    Direction.LEFT: (0, -1),
    Direction.RIGHT: (0, 1),
    Direction.DOWN: (1, 0),
}
OPPOSITE_DIRECTION = {
    Direction.UP: Direction.DOWN,
    Direction.LEFT: Direction.RIGHT,
    Direction.RIGHT: Direction.LEFT,
    Direction.DOWN: Direction.UP,
}
DIRECTION_BIT = {
    Direction.UP: UP_EDGE_BIT,
    Direction.LEFT: LEFT_EDGE_BIT,
    Direction.RIGHT: RIGHT_EDGE_BIT,
    Direction.DOWN: DOWN_EDGE_BIT,
}

# One bit per concrete orientation.  This is intentionally separate from the
# edge-bit encoding above: a domain describes rotations, not open pipe edges.
DOMAIN_BIT_BY_ORIENTATION = {
    Orientation.UP: 0b1000,
    Orientation.DOWN: 0b0001,
    Orientation.LEFT: 0b0100,
    Orientation.RIGHT: 0b0010,
    Orientation.HORIZONTAL: 0b01_0000,
    Orientation.VERTICAL: 0b10_0000,
}
ORIENTATION_BY_DOMAIN_MASK = {
    domain_mask: tuple(
        orientation
        for orientation in Orientation
        if domain_mask & DOMAIN_BIT_BY_ORIENTATION[orientation]
    )
    for domain_mask in range(64)
}

ORIENTATIONS_BY_TYPE = {
    PieceType.LOCK: CARDINAL_ORIENTATIONS,
    PieceType.JUNCTION: CARDINAL_ORIENTATIONS,
    PieceType.TURN: CARDINAL_ORIENTATIONS,
    PieceType.CONNECTION: (Orientation.HORIZONTAL, Orientation.VERTICAL),
}

# Lower scores are branched first.  The scale keeps the original ordering
# without relying on floating-point arithmetic in the selection loop.
BRANCH_WEIGHT_BY_TYPE = {
    PieceType.LOCK: 19,
    PieceType.JUNCTION: 10,
    PieceType.TURN: 15,
    PieceType.CONNECTION: 15,
}


def edge_mask(*directions: Direction) -> int:
    """Return the edge nibble formed by the supplied open directions."""
    return sum(DIRECTION_BIT[direction] for direction in directions)


# This nested mapping is the readable definition of every piece.  Runtime
# vectorization derives its dense array from this mapping; no positional table
# is maintained by hand.
OPEN_EDGES_BY_TYPE_AND_ORIENTATION = {
    PieceType.LOCK: {
        Orientation.UP: edge_mask(Direction.UP),
        Orientation.DOWN: edge_mask(Direction.DOWN),
        Orientation.LEFT: edge_mask(Direction.LEFT),
        Orientation.RIGHT: edge_mask(Direction.RIGHT),
    },
    PieceType.JUNCTION: {
        Orientation.UP: edge_mask(Direction.UP, Direction.LEFT, Direction.RIGHT),
        Orientation.DOWN: edge_mask(Direction.LEFT, Direction.RIGHT, Direction.DOWN),
        Orientation.LEFT: edge_mask(Direction.UP, Direction.LEFT, Direction.DOWN),
        Orientation.RIGHT: edge_mask(Direction.UP, Direction.RIGHT, Direction.DOWN),
    },
    PieceType.TURN: {
        Orientation.UP: edge_mask(Direction.UP, Direction.LEFT),
        Orientation.DOWN: edge_mask(Direction.RIGHT, Direction.DOWN),
        Orientation.LEFT: edge_mask(Direction.LEFT, Direction.DOWN),
        Orientation.RIGHT: edge_mask(Direction.UP, Direction.RIGHT),
    },
    PieceType.CONNECTION: {
        Orientation.HORIZONTAL: edge_mask(Direction.LEFT, Direction.RIGHT),
        Orientation.VERTICAL: edge_mask(Direction.UP, Direction.DOWN),
    },
}

OPEN_EDGE_MASK_LOOKUP = np.zeros(
    (MAX_PIECE_TYPE_CODE + 1, MAX_ORIENTATION_CODE + 1), dtype=np.uint8
)
for piece_type, masks_by_orientation in OPEN_EDGES_BY_TYPE_AND_ORIENTATION.items():
    for orientation, mask in masks_by_orientation.items():
        OPEN_EDGE_MASK_LOOKUP[piece_type, orientation] = mask
