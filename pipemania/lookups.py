"""Dense execution indexes generated from the named Pipe Mania rules.

This module contains no puzzle rules of its own.  It translates the readable
mappings in :mod:`pipemania.constants` into arrays used by the hot propagation
loop, keeping performance details out of the domain vocabulary.
"""

from __future__ import annotations

import numpy as np

from .constants import (
    BRANCH_WEIGHT_BY_TYPE,
    DOMAIN_BIT_BY_ORIENTATION,
    MAX_PIECE_TYPE_CODE,
    OPEN_EDGES_BY_TYPE_AND_ORIENTATION,
    ORIENTATION_BY_DOMAIN_MASK,
    ORIENTATIONS_BY_TYPE,
    Orientation,
)

BRANCH_WEIGHT_LOOKUP = np.zeros(MAX_PIECE_TYPE_CODE + 1, dtype=np.uint8)
for piece_type, weight in BRANCH_WEIGHT_BY_TYPE.items():
    BRANCH_WEIGHT_LOOKUP[piece_type] = weight

DOMAIN_MASK_BY_TYPE = np.zeros(MAX_PIECE_TYPE_CODE + 1, dtype=np.uint8)
for piece_type, orientations in ORIENTATIONS_BY_TYPE.items():
    DOMAIN_MASK_BY_TYPE[piece_type] = sum(
        DOMAIN_BIT_BY_ORIENTATION[orientation] for orientation in orientations
    )

OPEN_ORIENTATION_DOMAIN_BY_TYPE_AND_EDGE = np.zeros(
    (MAX_PIECE_TYPE_CODE + 1, 16), dtype=np.uint8
)
for piece_type, orientations in ORIENTATIONS_BY_TYPE.items():
    for edge_bit in (1, 2, 4, 8):
        OPEN_ORIENTATION_DOMAIN_BY_TYPE_AND_EDGE[piece_type, edge_bit] = sum(
            DOMAIN_BIT_BY_ORIENTATION[orientation]
            for orientation in orientations
            if OPEN_EDGES_BY_TYPE_AND_ORIENTATION[piece_type][orientation] & edge_bit
        )

ORIENTATION_COUNT_BY_DOMAIN_MASK = np.asarray(
    [4 if mask == 0 else mask.bit_count() for mask in range(64)], dtype=np.uint8
)
IS_SINGLE_ORIENTATION_DOMAIN = np.asarray(
    [mask != 0 and mask.bit_count() == 1 for mask in range(64)], dtype=np.bool_
)
FIRST_ORIENTATION_BY_DOMAIN_MASK = np.asarray(
    [
        ORIENTATION_BY_DOMAIN_MASK[mask][0] if mask else Orientation.UP
        for mask in range(64)
    ],
    dtype=np.uint8,
)

DOMAIN_MASK_BY_TYPE_REQUIRED_AND_FORBIDDEN = np.zeros(
    (MAX_PIECE_TYPE_CODE + 1, 16, 16), dtype=np.uint8
)
ORIENTATION_BY_TYPE_REQUIRED_EDGES = np.zeros(
    (MAX_PIECE_TYPE_CODE + 1, 16), dtype=np.uint8
)
ORIENTATION_BY_TYPE_FORBIDDEN_EDGES = np.zeros(
    (MAX_PIECE_TYPE_CODE + 1, 16), dtype=np.uint8
)
for piece_type, orientations in ORIENTATIONS_BY_TYPE.items():
    for required_edges in range(16):
        for forbidden_edges in range(16):
            domain = sum(
                DOMAIN_BIT_BY_ORIENTATION[orientation]
                for orientation in orientations
                if OPEN_EDGES_BY_TYPE_AND_ORIENTATION[piece_type][orientation]
                & required_edges
                == required_edges
                and not OPEN_EDGES_BY_TYPE_AND_ORIENTATION[piece_type][orientation]
                & forbidden_edges
            )
            DOMAIN_MASK_BY_TYPE_REQUIRED_AND_FORBIDDEN[
                piece_type, required_edges, forbidden_edges
            ] = domain

        required_orientation = next(
            (
                orientation
                for orientation in orientations
                if OPEN_EDGES_BY_TYPE_AND_ORIENTATION[piece_type][orientation]
                & required_edges
                == required_edges
            ),
            orientations[-1],
        )
        ORIENTATION_BY_TYPE_REQUIRED_EDGES[piece_type, required_edges] = (
            required_orientation
        )

    for forbidden_edges in range(16):
        forbidden_orientation = next(
            (
                orientation
                for orientation in orientations
                if not OPEN_EDGES_BY_TYPE_AND_ORIENTATION[piece_type][orientation]
                & forbidden_edges
            ),
            orientations[-1],
        )
        ORIENTATION_BY_TYPE_FORBIDDEN_EDGES[piece_type, forbidden_edges] = (
            forbidden_orientation
        )
