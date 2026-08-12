"""Board state, deterministic constraint propagation, and input parsing."""

from __future__ import annotations

import sys
from typing import TypeAlias

import numpy as np

from .constants import (
    CELL_ATTRIBUTE_COUNT,
    DIRECTION_BIT,
    DOMAIN_BIT_BY_ORIENTATION,
    DOWN_EDGE_BIT,
    LEFT_EDGE_BIT,
    OPEN_EDGE_MASK_LOOKUP,
    ORIENTATIONS_BY_TYPE,
    RIGHT_EDGE_BIT,
    UP_EDGE_BIT,
    CellField,
    CellStatus,
    Direction,
    Orientation,
    PieceType,
)
from .logic import (
    domain_from_orientations,
    orientations_from_mask,
    piece_from_string,
    string_from_orientation,
    string_from_type,
)
from .lookups import (
    BRANCH_WEIGHT_LOOKUP,
    DOMAIN_MASK_BY_TYPE,
    DOMAIN_MASK_BY_TYPE_REQUIRED_AND_FORBIDDEN,
    FIRST_ORIENTATION_BY_DOMAIN_MASK,
    IS_SINGLE_ORIENTATION_DOMAIN,
    OPEN_ORIENTATION_DOMAIN_BY_TYPE_AND_EDGE,
    ORIENTATION_BY_TYPE_FORBIDDEN_EDGES,
    ORIENTATION_BY_TYPE_REQUIRED_EDGES,
    ORIENTATION_COUNT_BY_DOMAIN_MASK,
)

BoardArray: TypeAlias = np.ndarray
CellPosition: TypeAlias = tuple[int, int]
RollbackMarker: TypeAlias = tuple[int, int, bool]

_UNRESOLVED_STATUS_CODE = int(CellStatus.UNRESOLVED)
_FIXED_STATUS_CODE = int(CellStatus.FIXED)
_CONSTRAINED_STATUS_CODE = int(CellStatus.CONSTRAINED)
_LOCK_TYPE_CODE = int(PieceType.LOCK)
_JUNCTION_TYPE_CODE = int(PieceType.JUNCTION)
_TURN_TYPE_CODE = int(PieceType.TURN)
_CONNECTION_TYPE_CODE = int(PieceType.CONNECTION)


def select_next_branch_cell(board: Board) -> CellPosition | None:
    """Choose the unresolved cell with the smallest weighted orientation domain."""
    unresolved_indices = np.flatnonzero(board.status_flat != _FIXED_STATUS_CODE)
    if unresolved_indices.size == 0:
        return None
    domain_masks = board.domains_flat[unresolved_indices]
    piece_types = board.piece_types_flat[unresolved_indices]
    scores = (
        ORIENTATION_COUNT_BY_DOMAIN_MASK[domain_masks]
        * BRANCH_WEIGHT_LOOKUP[piece_types]
    )
    selected_index = unresolved_indices[np.flatnonzero(scores == scores.min())[-1]]
    return divmod(int(selected_index), board.columns)


class Board:
    """A mutable Pipe Mania board backed by a compact NumPy tensor."""

    __slots__ = (
        "board_array",
        "fixed_number",
        "piece_types",
        "orientations",
        "status",
        "domains",
        "piece_types_flat",
        "orientations_flat",
        "status_flat",
        "domains_flat",
        "has_contradiction",
        "trail",
    )

    def __init__(self, board_array: BoardArray):
        self.board_array = board_array
        self._bind_views()
        self.fixed_number = 0
        self.has_contradiction = False
        self.trail: list[tuple[int, int, int, int]] | None = None
        self.propagate_until_stable(apply_border_constraints=True)

    @property
    def rows(self) -> int:
        return self.board_array.shape[0]

    @property
    def columns(self) -> int:
        return self.board_array.shape[1]

    def _bind_views(self) -> None:
        self.piece_types = self.board_array[:, :, CellField.PIECE_TYPE]
        self.orientations = self.board_array[:, :, CellField.ORIENTATION]
        self.status = self.board_array[:, :, CellField.STATUS]
        self.domains = self.board_array[:, :, CellField.DOMAIN]
        self.piece_types_flat = self.piece_types.reshape(-1)
        self.orientations_flat = self.orientations.reshape(-1)
        self.status_flat = self.status.reshape(-1)
        self.domains_flat = self.domains.reshape(-1)

    def clone(self) -> Board:
        clone = Board.__new__(Board)
        clone.board_array = self.board_array.copy()
        clone._bind_views()
        clone.fixed_number = self.fixed_number
        clone.has_contradiction = self.has_contradiction
        clone.trail = None
        return clone

    def begin_transaction(self) -> RollbackMarker:
        if self.trail is None:
            self.trail = []
        return len(self.trail), self.fixed_number, self.has_contradiction

    def _record_change(self, index: int) -> None:
        if self.trail is not None:
            self.trail.append(
                (
                    index,
                    int(self.orientations_flat[index]),
                    int(self.status_flat[index]),
                    int(self.domains_flat[index]),
                )
            )

    def rollback(self, marker: RollbackMarker) -> None:
        if self.trail is None:
            return
        trail_start, self.fixed_number, self.has_contradiction = marker
        for index, orientation, status, domain in reversed(self.trail[trail_start:]):
            self.orientations_flat[index] = orientation
            self.status_flat[index] = status
            self.domains_flat[index] = domain
        del self.trail[trail_start:]

    def __repr__(self) -> str:
        return (
            "\n".join(
                "\t".join(
                    string_from_type(piece_type) + string_from_orientation(orientation)
                    for piece_type, orientation in zip(
                        type_row, orientation_row, strict=True
                    )
                )
                for type_row, orientation_row in zip(
                    self.piece_types, self.orientations, strict=True
                )
            )
            + "\n"
        )

    def to_debug_string(self) -> str:
        rows = []
        for row in range(self.rows):
            cells = []
            for column in range(self.columns):
                piece_code = string_from_type(self.piece_types[row, column])
                if self.status[row, column] == CellStatus.FIXED:
                    cells.append(
                        piece_code
                        + string_from_orientation(self.orientations[row, column])
                    )
                elif self.status[row, column] == CellStatus.CONSTRAINED:
                    cells.append(f"{piece_code}{int(self.domains[row, column]):04b}")
                else:
                    cells.append(f"{piece_code}_1111")
            rows.append("\t".join(cells))
        return "\n".join(rows)

    def can_emit(self, direction: Direction, row: int, column: int) -> bool:
        return bool(
            OPEN_EDGE_MASK_LOOKUP[
                self.piece_types[row, column], self.orientations[row, column]
            ]
            & DIRECTION_BIT[direction]
        )

    def can_receive(self, direction: Direction, row: int, column: int) -> bool:
        opposite_direction = {
            Direction.UP: Direction.DOWN,
            Direction.DOWN: Direction.UP,
            Direction.LEFT: Direction.RIGHT,
            Direction.RIGHT: Direction.LEFT,
        }[direction]
        return self.can_emit(opposite_direction, row, column)

    def piece_actions(self, row: int, column: int) -> tuple[Orientation, ...]:
        if self.status[row, column] == CellStatus.CONSTRAINED:
            return orientations_from_mask(int(self.domains[row, column]))
        piece_type = PieceType(self.piece_types[row, column])
        current_orientation = Orientation(self.orientations[row, column])
        return tuple(
            orientation
            for orientation in ORIENTATIONS_BY_TYPE[piece_type]
            if orientation != current_orientation
        )

    def relax_border_piece(self, row: int, column: int) -> None:
        index = row * self.columns + column
        _, forbidden_edges = self._neighbor_edge_constraints_at(index)
        self._restrict_domain(index, 0, forbidden_edges)

    def _fix_cell(self, row: int, column: int, orientation: Orientation) -> None:
        self.orientations[row, column] = orientation
        self.status[row, column] = CellStatus.FIXED

    def _set_domain(self, row: int, column: int, *orientations: Orientation) -> None:
        self.domains[row, column] = domain_from_orientations(*orientations)
        self.status[row, column] = CellStatus.CONSTRAINED

    def _fix_from_required_edges(self, index: int, required_edges: int) -> None:
        self._record_change(index)
        self.orientations_flat[index] = ORIENTATION_BY_TYPE_REQUIRED_EDGES[
            self.piece_types_flat[index], required_edges
        ]
        self.status_flat[index] = _FIXED_STATUS_CODE

    def _fix_from_forbidden_edges(self, index: int, forbidden_edges: int) -> None:
        self._record_change(index)
        self.orientations_flat[index] = ORIENTATION_BY_TYPE_FORBIDDEN_EDGES[
            self.piece_types_flat[index], forbidden_edges
        ]
        self.status_flat[index] = _FIXED_STATUS_CODE

    def _restrict_domain(
        self, index: int, required_edges: int, forbidden_edges: int
    ) -> bool:
        self._record_change(index)
        allowed_domain = DOMAIN_MASK_BY_TYPE_REQUIRED_AND_FORBIDDEN[
            self.piece_types_flat[index], required_edges, forbidden_edges
        ]
        if self.status_flat[index] == _FIXED_STATUS_CODE:
            current_orientation = self.orientations_flat[index]
            if (
                not allowed_domain
                & DOMAIN_BIT_BY_ORIENTATION[Orientation(current_orientation)]
            ):
                self.has_contradiction = True
            return False
        if self.status_flat[index] == _CONSTRAINED_STATUS_CODE:
            self.domains_flat[index] &= allowed_domain
        else:
            self.domains_flat[index] = allowed_domain
            self.status_flat[index] = _CONSTRAINED_STATUS_CODE
        domain = int(self.domains_flat[index])
        if domain == 0:
            self.has_contradiction = True
            return False
        self.orientations_flat[index] = FIRST_ORIENTATION_BY_DOMAIN_MASK[domain]
        if not IS_SINGLE_ORIENTATION_DOMAIN[domain]:
            return False
        self.status_flat[index] = _FIXED_STATUS_CODE
        self._propagate_predecessors(index)
        return True

    def _propagate_predecessors(self, index: int) -> None:
        row, column = divmod(index, self.columns)
        if row > 0 and self.status_flat[index - self.columns] != _FIXED_STATUS_CODE:
            self._propagate_cell(index - self.columns)
        if column > 0 and self.status_flat[index - 1] != _FIXED_STATUS_CODE:
            self._propagate_cell(index - 1)

    def _domain_mask_at(self, index: int) -> int:
        """Return every orientation still allowed for one cell."""
        if self.status_flat[index] == _FIXED_STATUS_CODE:
            return int(
                DOMAIN_BIT_BY_ORIENTATION[Orientation(self.orientations_flat[index])]
            )
        if self.status_flat[index] == _CONSTRAINED_STATUS_CODE:
            return int(self.domains_flat[index])
        return int(DOMAIN_MASK_BY_TYPE[self.piece_types_flat[index]])

    def _restrict_to_mask(self, index: int, allowed_domain: int) -> bool:
        """Intersect a cell domain with ``allowed_domain`` and report change."""
        previous_domain = self._domain_mask_at(index)
        domain = previous_domain & allowed_domain
        if domain == previous_domain:
            return False
        self._record_change(index)
        if domain == 0:
            self.has_contradiction = True
            return True
        self.domains_flat[index] = domain
        self.orientations_flat[index] = FIRST_ORIENTATION_BY_DOMAIN_MASK[domain]
        if IS_SINGLE_ORIENTATION_DOMAIN[domain]:
            self.status_flat[index] = _FIXED_STATUS_CODE
            self._propagate_predecessors(index)
        else:
            self.status_flat[index] = _CONSTRAINED_STATUS_CODE
        return True

    def _arc_consistency_pass(self) -> bool:
        """Remove orientations with no edge-compatible neighbor orientation."""
        changed = False
        for index in range(self.status_flat.size):
            if self.status_flat[index] == _FIXED_STATUS_CODE:
                continue
            column = index % self.columns
            for neighbor, edge, opposite_edge in (
                (index - self.columns, UP_EDGE_BIT, DOWN_EDGE_BIT),
                (index - 1, LEFT_EDGE_BIT, RIGHT_EDGE_BIT),
                (index + 1, RIGHT_EDGE_BIT, LEFT_EDGE_BIT),
                (index + self.columns, DOWN_EDGE_BIT, UP_EDGE_BIT),
            ):
                if (
                    (edge == UP_EDGE_BIT and index < self.columns)
                    or (edge == LEFT_EDGE_BIT and column == 0)
                    or (edge == RIGHT_EDGE_BIT and column == self.columns - 1)
                    or (
                        edge == DOWN_EDGE_BIT
                        and index >= self.status_flat.size - self.columns
                    )
                ):
                    continue
                neighbor_type = self.piece_types_flat[neighbor]
                neighbor_domain = self._domain_mask_at(neighbor)
                neighbor_open_domain = OPEN_ORIENTATION_DOMAIN_BY_TYPE_AND_EDGE[
                    neighbor_type, opposite_edge
                ]
                current_type = self.piece_types_flat[index]
                current_open_domain = OPEN_ORIENTATION_DOMAIN_BY_TYPE_AND_EDGE[
                    current_type, edge
                ]
                allowed_domain = 0
                if neighbor_domain & neighbor_open_domain:
                    allowed_domain |= current_open_domain
                if neighbor_domain & ~neighbor_open_domain:
                    allowed_domain |= (
                        DOMAIN_MASK_BY_TYPE[current_type] & ~current_open_domain
                    )
                changed |= self._restrict_to_mask(index, allowed_domain)
                if self.has_contradiction:
                    return True
        return changed

    def relax_piece_with_dependencies(self, row: int, column: int) -> None:
        self._propagate_cell(row * self.columns + column)

    def _propagate_cell(self, index: int) -> bool:
        if self.status_flat[index] == _FIXED_STATUS_CODE or self.has_contradiction:
            return False
        required_edges, forbidden_edges = self._neighbor_edge_constraints_at(index)
        required_count = ORIENTATION_COUNT_BY_DOMAIN_MASK[required_edges]
        forbidden_count = ORIENTATION_COUNT_BY_DOMAIN_MASK[forbidden_edges]
        piece_type = self.piece_types_flat[index]
        fixed = False
        if piece_type == _JUNCTION_TYPE_CODE:
            if required_count == 3:
                self._fix_from_required_edges(index, required_edges)
                fixed = True
            elif required_count in (1, 2):
                fixed = self._restrict_domain(index, required_edges, 0)
        elif piece_type == _CONNECTION_TYPE_CODE and required_count in (1, 2):
            self._fix_from_required_edges(index, required_edges)
            fixed = True
        elif piece_type == _TURN_TYPE_CODE:
            if required_count == 2:
                self._fix_from_required_edges(index, required_edges)
                fixed = True
            elif required_count == 1:
                fixed = self._restrict_domain(index, required_edges, 0)
        elif piece_type == _LOCK_TYPE_CODE and required_count == 1:
            self._fix_from_required_edges(index, required_edges)
            fixed = True
        if not fixed:
            if piece_type == _JUNCTION_TYPE_CODE and forbidden_count == 1:
                self._fix_from_forbidden_edges(index, forbidden_edges)
                fixed = True
            elif piece_type == _TURN_TYPE_CODE:
                if forbidden_count == 2:
                    self._fix_from_forbidden_edges(index, forbidden_edges)
                    fixed = True
                elif forbidden_count == 1:
                    self._restrict_domain(index, 0, forbidden_edges)
            elif piece_type == _LOCK_TYPE_CODE:
                if forbidden_count == 3:
                    self._fix_from_forbidden_edges(index, forbidden_edges)
                    fixed = True
                elif forbidden_count in (1, 2):
                    self._restrict_domain(index, 0, forbidden_edges)
            elif piece_type == _CONNECTION_TYPE_CODE and forbidden_count in (1, 2):
                self._fix_from_forbidden_edges(index, forbidden_edges)
                fixed = True
        if fixed:
            self._propagate_predecessors(index)
        return fixed

    def _neighbor_edge_constraints_at(self, index: int) -> tuple[int, int]:
        """Return edge masks required and forbidden by fixed neighbors/borders."""
        required_edges = 0
        forbidden_edges = 0
        columns = self.columns
        column = index % columns

        if index < columns:
            forbidden_edges |= UP_EDGE_BIT
        elif self.status_flat[index - columns] == _FIXED_STATUS_CODE:
            neighbor_edges = OPEN_EDGE_MASK_LOOKUP[
                self.piece_types_flat[index - columns],
                self.orientations_flat[index - columns],
            ]
            if neighbor_edges & DOWN_EDGE_BIT:
                required_edges |= UP_EDGE_BIT
            else:
                forbidden_edges |= UP_EDGE_BIT

        if column == 0:
            forbidden_edges |= LEFT_EDGE_BIT
        elif self.status_flat[index - 1] == _FIXED_STATUS_CODE:
            neighbor_edges = OPEN_EDGE_MASK_LOOKUP[
                self.piece_types_flat[index - 1], self.orientations_flat[index - 1]
            ]
            if neighbor_edges & RIGHT_EDGE_BIT:
                required_edges |= LEFT_EDGE_BIT
            else:
                forbidden_edges |= LEFT_EDGE_BIT

        if column == columns - 1:
            forbidden_edges |= RIGHT_EDGE_BIT
        elif self.status_flat[index + 1] == _FIXED_STATUS_CODE:
            neighbor_edges = OPEN_EDGE_MASK_LOOKUP[
                self.piece_types_flat[index + 1], self.orientations_flat[index + 1]
            ]
            if neighbor_edges & LEFT_EDGE_BIT:
                required_edges |= RIGHT_EDGE_BIT
            else:
                forbidden_edges |= RIGHT_EDGE_BIT

        if index >= self.status_flat.size - columns:
            forbidden_edges |= DOWN_EDGE_BIT
        elif self.status_flat[index + columns] == _FIXED_STATUS_CODE:
            neighbor_edges = OPEN_EDGE_MASK_LOOKUP[
                self.piece_types_flat[index + columns],
                self.orientations_flat[index + columns],
            ]
            if neighbor_edges & UP_EDGE_BIT:
                required_edges |= DOWN_EDGE_BIT
            else:
                forbidden_edges |= DOWN_EDGE_BIT
        return required_edges, forbidden_edges

    def preprocess(self, bypass_border: bool = False) -> int:
        if not bypass_border:
            for row in range(self.rows):
                for column in range(self.columns):
                    if row in (0, self.rows - 1) or column in (0, self.columns - 1):
                        self.relax_border_piece(row, column)
        for index in np.flatnonzero(self.status_flat != _FIXED_STATUS_CODE):
            self._propagate_cell(int(index))
        self.fixed_number = int(
            np.count_nonzero(self.status_flat == _FIXED_STATUS_CODE)
        )
        return self.fixed_number

    def propagate_until_stable(self, apply_border_constraints: bool = False) -> int:
        if self.has_contradiction:
            return self.fixed_number
        previous_fixed_count = self.fixed_number
        fixed_count = self.preprocess(bypass_border=not apply_border_constraints)
        while fixed_count != previous_fixed_count and not self.has_contradiction:
            previous_fixed_count = fixed_count
            fixed_count = self.preprocess(bypass_border=True)
        while self._arc_consistency_pass() and not self.has_contradiction:
            previous_fixed_count = self.fixed_number
            fixed_count = self.preprocess(bypass_border=True)
            while fixed_count != previous_fixed_count and not self.has_contradiction:
                previous_fixed_count = fixed_count
                fixed_count = self.preprocess(bypass_border=True)
        return fixed_count

    @staticmethod
    def _build_matrix(lines: list[str]) -> BoardArray:
        board_size = len(lines)
        matrix = np.zeros(
            (board_size, board_size, CELL_ATTRIBUTE_COUNT), dtype=np.uint8
        )
        for row, line in enumerate(lines):
            tokens = line.split()
            if len(tokens) != board_size:
                raise ValueError(
                    "The board must be square and contain one token per cell."
                )
            for column, token in enumerate(tokens):
                piece_type, orientation = piece_from_string(token)
                matrix[row, column, CellField.PIECE_TYPE] = piece_type
                matrix[row, column, CellField.ORIENTATION] = orientation
        return matrix

    @classmethod
    def from_lines(cls, lines: list[str]) -> Board:
        return cls(cls._build_matrix(lines))

    @classmethod
    def build_preprocessing_story(cls, lines: list[str]) -> list[tuple[str, str]]:
        """Return snapshots of local propagation followed by AC-3 pruning."""
        board = cls.__new__(cls)
        board.board_array = cls._build_matrix(lines)
        board._bind_views()
        board.fixed_number = 0
        board.has_contradiction = False
        board.trail = None
        story = [("Raw input", board.to_debug_string())]
        fixed_count = board.preprocess(bypass_border=False)
        story.append(("After local constraints", board.to_debug_string()))

        previous_fixed_count = 0
        while fixed_count != previous_fixed_count and not board.has_contradiction:
            previous_fixed_count = fixed_count
            fixed_count = board.preprocess(bypass_border=True)
        story.append(("After fixed-neighbor propagation", board.to_debug_string()))

        while board._arc_consistency_pass() and not board.has_contradiction:
            previous_fixed_count = board.fixed_number
            fixed_count = board.preprocess(bypass_border=True)
            while fixed_count != previous_fixed_count and not board.has_contradiction:
                previous_fixed_count = fixed_count
                fixed_count = board.preprocess(bypass_border=True)
        story.append(("After AC-3 domain consistency", board.to_debug_string()))
        return story

    @staticmethod
    def parse_instance() -> Board:
        return Board.from_lines(sys.stdin.readlines())
