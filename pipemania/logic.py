"""Pure functions for parsing pieces and reasoning about orientation domains."""

from __future__ import annotations

from .constants import (
    CARDINAL_ORIENTATIONS,
    DOMAIN_BIT_BY_ORIENTATION,
    OPEN_EDGES_BY_TYPE_AND_ORIENTATION,
    Orientation,
    PieceType,
)

PIECE_TYPE_BY_CODE = {
    "F": PieceType.LOCK,
    "B": PieceType.JUNCTION,
    "V": PieceType.TURN,
    "L": PieceType.CONNECTION,
}
CODE_BY_PIECE_TYPE = {
    piece_type: code for code, piece_type in PIECE_TYPE_BY_CODE.items()
}

ORIENTATION_BY_CODE = {
    "C": Orientation.UP,
    "B": Orientation.DOWN,
    "E": Orientation.LEFT,
    "D": Orientation.RIGHT,
    "H": Orientation.HORIZONTAL,
    "V": Orientation.VERTICAL,
}
CODE_BY_ORIENTATION = {
    orientation: code for code, orientation in ORIENTATION_BY_CODE.items()
}


def piece_from_string(piece_code: str) -> tuple[PieceType, Orientation]:
    """Parse a two-character assignment token such as ``"VC"`` or ``"LH"``."""
    if len(piece_code) != 2:
        raise ValueError(f"Invalid piece token: {piece_code!r}")
    try:
        return PIECE_TYPE_BY_CODE[piece_code[0]], ORIENTATION_BY_CODE[piece_code[1]]
    except KeyError as error:
        raise ValueError(f"Invalid piece token: {piece_code!r}") from error


def string_from_type(piece_type: PieceType | int) -> str:
    """Return the one-character assignment code for a piece family."""
    return CODE_BY_PIECE_TYPE[PieceType(piece_type)]


def string_from_orientation(orientation: Orientation | int) -> str:
    """Return the one-character assignment code for an orientation."""
    return CODE_BY_ORIENTATION[Orientation(orientation)]


def open_edge_mask(piece_type: PieceType | int, orientation: Orientation | int) -> int:
    """Return the four-bit edge mask for an oriented piece."""
    return OPEN_EDGES_BY_TYPE_AND_ORIENTATION[PieceType(piece_type)][
        Orientation(orientation)
    ]


def domain_from_orientations(*orientations: Orientation | int) -> int:
    """Encode the supplied orientations as a compact bit domain."""
    return sum(
        DOMAIN_BIT_BY_ORIENTATION[Orientation(orientation)]
        for orientation in orientations
    )


def orientations_from_mask(domain_mask: int) -> tuple[Orientation, ...]:
    """Decode a domain mask into its allowed orientations."""
    return tuple(
        orientation
        for orientation in Orientation
        if domain_mask & DOMAIN_BIT_BY_ORIENTATION[orientation]
    )


def add_orientation(domain_mask: int, orientation: Orientation | int) -> int:
    """Add one orientation to a domain mask."""
    return domain_mask | DOMAIN_BIT_BY_ORIENTATION[Orientation(orientation)]


def remove_orientation(domain_mask: int, orientation: Orientation | int) -> int:
    """Remove one orientation from a domain mask."""
    return domain_mask & ~DOMAIN_BIT_BY_ORIENTATION[Orientation(orientation)]


def count_orientations(domain_mask: int) -> int:
    """Return the number of allowed orientations; zero means unrestricted."""
    return len(CARDINAL_ORIENTATIONS) if domain_mask == 0 else domain_mask.bit_count()


def is_unique_mask(domain_mask: int) -> bool:
    """Return whether a domain contains exactly one orientation."""
    return domain_mask != 0 and domain_mask.bit_count() == 1
