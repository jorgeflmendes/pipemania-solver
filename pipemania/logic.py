"""Low-level conversion and orientation helpers."""

from __future__ import annotations

import numpy as np

from .constants import (
    DIRECTION_DOWN,
    DIRECTION_LEFT,
    DIRECTION_RIGHT,
    DIRECTION_UP,
    ORIENTATION_DOWN,
    ORIENTATION_HORIZONTAL,
    ORIENTATION_LEFT,
    ORIENTATION_RIGHT,
    ORIENTATION_UP,
    ORIENTATION_VERTICAL,
    TYPE_CONNECTION,
    TYPE_JUNCTION,
    TYPE_LOCK,
    TYPE_TURN,
)


def piece_from_string(value: str) -> np.ndarray:
    orientation = {
        "C": ORIENTATION_UP,
        "B": ORIENTATION_DOWN,
        "E": ORIENTATION_LEFT,
        "D": ORIENTATION_RIGHT,
        "H": ORIENTATION_HORIZONTAL,
        "V": ORIENTATION_VERTICAL,
    }[value[1]]
    piece_type = {
        "F": TYPE_LOCK,
        "B": TYPE_JUNCTION,
        "V": TYPE_TURN,
        "L": TYPE_CONNECTION,
    }[value[0]]
    return np.array([piece_type, orientation], dtype=np.uint8)


def string_from_type(piece_type: np.uint8) -> str:
    return {
        TYPE_LOCK: "F",
        TYPE_JUNCTION: "B",
        TYPE_TURN: "V",
        TYPE_CONNECTION: "L",
    }[piece_type]


def string_from_orientation(orientation: np.uint8) -> str:
    return {
        ORIENTATION_UP: "C",
        ORIENTATION_DOWN: "B",
        ORIENTATION_LEFT: "E",
        ORIENTATION_RIGHT: "D",
        ORIENTATION_HORIZONTAL: "H",
        ORIENTATION_VERTICAL: "V",
    }[orientation]


def directions_from_piece(
    piece_type: np.uint8, piece_orientation: np.uint8
) -> np.ndarray:
    if piece_type == TYPE_JUNCTION:
        return {
            ORIENTATION_UP: np.array(
                [DIRECTION_UP, DIRECTION_LEFT, DIRECTION_RIGHT], dtype=np.uint8
            ),
            ORIENTATION_LEFT: np.array(
                [DIRECTION_UP, DIRECTION_LEFT, DIRECTION_DOWN], dtype=np.uint8
            ),
            ORIENTATION_RIGHT: np.array(
                [DIRECTION_UP, DIRECTION_RIGHT, DIRECTION_DOWN], dtype=np.uint8
            ),
            ORIENTATION_DOWN: np.array(
                [DIRECTION_LEFT, DIRECTION_RIGHT, DIRECTION_DOWN], dtype=np.uint8
            ),
        }[piece_orientation]
    if piece_type == TYPE_LOCK:
        return {
            ORIENTATION_UP: np.array([DIRECTION_UP], dtype=np.uint8),
            ORIENTATION_LEFT: np.array([DIRECTION_LEFT], dtype=np.uint8),
            ORIENTATION_RIGHT: np.array([DIRECTION_RIGHT], dtype=np.uint8),
            ORIENTATION_DOWN: np.array([DIRECTION_DOWN], dtype=np.uint8),
        }[piece_orientation]
    if piece_type == TYPE_TURN:
        return {
            ORIENTATION_UP: np.array([DIRECTION_UP, DIRECTION_LEFT], dtype=np.uint8),
            ORIENTATION_LEFT: np.array(
                [DIRECTION_LEFT, DIRECTION_DOWN], dtype=np.uint8
            ),
            ORIENTATION_RIGHT: np.array(
                [DIRECTION_UP, DIRECTION_RIGHT], dtype=np.uint8
            ),
            ORIENTATION_DOWN: np.array(
                [DIRECTION_RIGHT, DIRECTION_DOWN], dtype=np.uint8
            ),
        }[piece_orientation]
    return {
        ORIENTATION_VERTICAL: np.array([DIRECTION_UP, DIRECTION_DOWN], dtype=np.uint8),
        ORIENTATION_HORIZONTAL: np.array(
            [DIRECTION_LEFT, DIRECTION_RIGHT], dtype=np.uint8
        ),
    }[piece_orientation]


def orientations_from_mask(mask: int) -> np.ndarray:
    mapping = {
        0b0000: [],
        0b1000: [ORIENTATION_UP],
        0b0100: [ORIENTATION_LEFT],
        0b0010: [ORIENTATION_RIGHT],
        0b0001: [ORIENTATION_DOWN],
        0b0110: [ORIENTATION_LEFT, ORIENTATION_RIGHT],
        0b1010: [ORIENTATION_UP, ORIENTATION_RIGHT],
        0b0011: [ORIENTATION_RIGHT, ORIENTATION_DOWN],
        0b1100: [ORIENTATION_UP, ORIENTATION_LEFT],
        0b0101: [ORIENTATION_LEFT, ORIENTATION_DOWN],
        0b1001: [ORIENTATION_UP, ORIENTATION_DOWN],
        0b0111: [ORIENTATION_LEFT, ORIENTATION_RIGHT, ORIENTATION_DOWN],
        0b1011: [ORIENTATION_UP, ORIENTATION_RIGHT, ORIENTATION_DOWN],
        0b1101: [ORIENTATION_UP, ORIENTATION_LEFT, ORIENTATION_DOWN],
        0b1110: [ORIENTATION_UP, ORIENTATION_LEFT, ORIENTATION_RIGHT],
        0b1111: [ORIENTATION_UP, ORIENTATION_LEFT, ORIENTATION_RIGHT, ORIENTATION_DOWN],
    }
    return np.array(mapping[mask], dtype=np.uint8)


def add_orientation(mask: int, orientation: np.uint8) -> int:
    bit = {
        ORIENTATION_UP: 0b1000,
        ORIENTATION_LEFT: 0b0100,
        ORIENTATION_RIGHT: 0b0010,
        ORIENTATION_DOWN: 0b0001,
    }[orientation]
    return mask ^ bit


def remove_orientation(mask: int, orientation: np.uint8) -> int:
    bit = {
        ORIENTATION_UP: 0b0111,
        ORIENTATION_LEFT: 0b1011,
        ORIENTATION_RIGHT: 0b1101,
        ORIENTATION_DOWN: 0b1110,
    }[orientation]
    return mask & bit


def intersect_mask(mask_a: int, mask_b: int) -> int:
    return mask_a & mask_b


def inverse_direction(direction: np.uint8) -> np.uint8:
    return {
        DIRECTION_UP: DIRECTION_DOWN,
        DIRECTION_LEFT: DIRECTION_RIGHT,
        DIRECTION_RIGHT: DIRECTION_LEFT,
        DIRECTION_DOWN: DIRECTION_UP,
    }[direction]


def is_unique_mask(mask: int) -> bool:
    return mask in {0b1000, 0b0100, 0b0010, 0b0001}


def count_orientations(mask: int) -> int:
    if mask == 0:
        return 4
    count = 0
    while mask:
        count += mask & 1
        mask >>= 1
    return count


def weighted_orientation_count(
    mask: int, piece_type: np.uint8, _fixed_neighbors: np.uint8
) -> float:
    weight = {
        TYPE_JUNCTION: 0.50,
        TYPE_CONNECTION: 0.75,
        TYPE_TURN: 0.75,
        TYPE_LOCK: 0.95,
    }[piece_type]
    return count_orientations(mask) * weight
