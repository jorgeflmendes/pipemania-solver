"""Shared constants used across the solver."""

from __future__ import annotations

import numpy as np

ORIENTATION_UP = np.uint8(0)
ORIENTATION_DOWN = np.uint8(1)
ORIENTATION_LEFT = np.uint8(2)
ORIENTATION_RIGHT = np.uint8(3)
ORIENTATION_HORIZONTAL = np.uint8(4)
ORIENTATION_VERTICAL = np.uint8(5)

TYPE_LOCK = np.uint8(6)
TYPE_JUNCTION = np.uint8(7)
TYPE_TURN = np.uint8(8)
TYPE_CONNECTION = np.uint8(9)

DIRECTION_UP = np.uint8(0)
DIRECTION_LEFT = np.uint8(1)
DIRECTION_RIGHT = np.uint8(2)
DIRECTION_DOWN = np.uint8(3)

DIRECTION_OPERATIONS = {
    DIRECTION_UP: lambda row, col: (row - 1, col),
    DIRECTION_DOWN: lambda row, col: (row + 1, col),
    DIRECTION_LEFT: lambda row, col: (row, col - 1),
    DIRECTION_RIGHT: lambda row, col: (row, col + 1),
}

PIECE_COUNT = 0
