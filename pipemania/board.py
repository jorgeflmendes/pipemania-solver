"""Board representation and constraint propagation logic."""

from __future__ import annotations

import copy
import sys

import numpy as np

from . import constants
from .constants import (
    DIRECTION_DOWN,
    DIRECTION_LEFT,
    DIRECTION_OPERATIONS,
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
from .logic import (
    add_orientation,
    intersect_mask,
    inverse_direction,
    is_unique_mask,
    orientations_from_mask,
    piece_from_string,
    remove_orientation,
    string_from_orientation,
    string_from_type,
    weighted_orientation_count,
)


def select_next_branch_cell(state) -> np.ndarray | None:
    board_array = state.board.board_array
    candidate_mask = (board_array[:, :, 2] != 1) & (
        (board_array[:, :, 2] == 0) | (board_array[:, :, 2] == 2)
    )
    indices = np.argwhere(candidate_mask)
    if len(indices) == 0:
        return None

    orientation_masks = board_array[indices[:, 0], indices[:, 1], 4]
    piece_types = board_array[indices[:, 0], indices[:, 1], 0]
    fixed_neighbors = board_array[indices[:, 0], indices[:, 1], 3]
    orientation_weights = np.vectorize(weighted_orientation_count)(
        orientation_masks, piece_types, fixed_neighbors
    )

    minimum_indices = np.where(orientation_weights == np.min(orientation_weights))[0]
    return indices[minimum_indices[-1]]


class Board:
    """Mutable board state backed by a compact NumPy tensor."""

    def __init__(self, board_array: np.ndarray):
        self.board_array = board_array
        self.fixed_number = 0

        constants.PIECE_COUNT = board_array.shape[0] * board_array.shape[1]
        last_fixed_number = self.fixed_number
        current = self.preprocess(bypass_border=False)
        while last_fixed_number != current:
            last_fixed_number = current
            current = self.preprocess(bypass_border=True)

    def __repr__(self) -> str:
        rows = []
        for row in range(self.board_array.shape[0]):
            cells = []
            for col in range(self.board_array.shape[1]):
                cells.append(
                    f"{string_from_type(self.board_array[row, col, 0])}"
                    f"{string_from_orientation(self.board_array[row, col, 1])}"
                )
            rows.append("\t".join(cells))
        return "\n".join(rows) + "\n"

    def to_debug_string(self) -> str:
        rows = []
        for row in range(self.board_array.shape[0]):
            cells = []
            for col in range(self.board_array.shape[1]):
                piece_code = string_from_type(self.board_array[row, col, 0])
                if self.board_array[row, col, 2] == 1:
                    cell = (
                        f"{piece_code}"
                        f"{string_from_orientation(self.board_array[row, col, 1])}"
                    )
                elif self.board_array[row, col, 2] == 2:
                    cell = f"{piece_code}{int(self.board_array[row, col, 4]):04b}"
                else:
                    cell = f"{piece_code}_{0b1111:04b}"
                cells.append(cell)
            rows.append("\t".join(cells))
        return "\n".join(rows)

    def can_emit(self, direction: np.uint8, row: int, col: int) -> bool:
        tile_type = self.board_array[row, col, 0]
        orientation = self.board_array[row, col, 1]

        if tile_type == TYPE_LOCK:
            return (
                (orientation == ORIENTATION_UP and direction == DIRECTION_UP)
                or (orientation == ORIENTATION_DOWN and direction == DIRECTION_DOWN)
                or (orientation == ORIENTATION_LEFT and direction == DIRECTION_LEFT)
                or (orientation == ORIENTATION_RIGHT and direction == DIRECTION_RIGHT)
            )
        if tile_type == TYPE_JUNCTION:
            return (
                (orientation == ORIENTATION_UP and direction != DIRECTION_DOWN)
                or (orientation == ORIENTATION_DOWN and direction != DIRECTION_UP)
                or (orientation == ORIENTATION_LEFT and direction != DIRECTION_RIGHT)
                or (orientation == ORIENTATION_RIGHT and direction != DIRECTION_LEFT)
            )
        if tile_type == TYPE_TURN:
            return (
                (
                    orientation == ORIENTATION_UP
                    and direction in (DIRECTION_LEFT, DIRECTION_UP)
                )
                or (
                    orientation == ORIENTATION_DOWN
                    and direction in (DIRECTION_RIGHT, DIRECTION_DOWN)
                )
                or (
                    orientation == ORIENTATION_LEFT
                    and direction in (DIRECTION_LEFT, DIRECTION_DOWN)
                )
                or (
                    orientation == ORIENTATION_RIGHT
                    and direction in (DIRECTION_RIGHT, DIRECTION_UP)
                )
            )
        return (
            orientation == ORIENTATION_HORIZONTAL
            and direction in (DIRECTION_LEFT, DIRECTION_RIGHT)
        ) or (
            orientation == ORIENTATION_VERTICAL
            and direction in (DIRECTION_DOWN, DIRECTION_UP)
        )

    def can_receive(self, direction: np.uint8, row: int, col: int) -> bool:
        tile_type = self.board_array[row, col, 0]
        orientation = self.board_array[row, col, 1]

        if tile_type == TYPE_LOCK:
            return (
                (orientation == ORIENTATION_UP and direction == DIRECTION_DOWN)
                or (orientation == ORIENTATION_DOWN and direction == DIRECTION_UP)
                or (orientation == ORIENTATION_LEFT and direction == DIRECTION_RIGHT)
                or (orientation == ORIENTATION_RIGHT and direction == DIRECTION_LEFT)
            )
        if tile_type == TYPE_JUNCTION:
            return (
                (orientation == ORIENTATION_UP and direction != DIRECTION_UP)
                or (orientation == ORIENTATION_DOWN and direction != DIRECTION_DOWN)
                or (orientation == ORIENTATION_LEFT and direction != DIRECTION_LEFT)
                or (orientation == ORIENTATION_RIGHT and direction != DIRECTION_RIGHT)
            )
        if tile_type == TYPE_TURN:
            return (
                (
                    orientation == ORIENTATION_UP
                    and direction in (DIRECTION_RIGHT, DIRECTION_DOWN)
                )
                or (
                    orientation == ORIENTATION_DOWN
                    and direction in (DIRECTION_LEFT, DIRECTION_UP)
                )
                or (
                    orientation == ORIENTATION_LEFT
                    and direction in (DIRECTION_RIGHT, DIRECTION_UP)
                )
                or (
                    orientation == ORIENTATION_RIGHT
                    and direction in (DIRECTION_LEFT, DIRECTION_DOWN)
                )
            )
        return (
            orientation == ORIENTATION_HORIZONTAL
            and direction in (DIRECTION_LEFT, DIRECTION_RIGHT)
        ) or (
            orientation == ORIENTATION_VERTICAL
            and direction in (DIRECTION_DOWN, DIRECTION_UP)
        )

    def piece_actions(self, row: int, col: int) -> np.ndarray:
        if self.board_array[row, col, 2] == 2:
            return orientations_from_mask(self.board_array[row, col, 4])
        elif self.board_array[row, col, 0] == TYPE_CONNECTION:
            options = np.array(
                [ORIENTATION_VERTICAL, ORIENTATION_HORIZONTAL], dtype=np.uint8
            )
        else:
            options = np.array(
                [ORIENTATION_UP, ORIENTATION_DOWN, ORIENTATION_LEFT, ORIENTATION_RIGHT],
                dtype=np.uint8,
            )
        return np.setdiff1d(options, self.board_array[row, col, 1])

    def _mark_neighbors_as_more_constrained(self, row: int, col: int) -> None:
        for direction in (
            DIRECTION_UP,
            DIRECTION_LEFT,
            DIRECTION_RIGHT,
            DIRECTION_DOWN,
        ):
            other_row, other_col = DIRECTION_OPERATIONS[direction](row, col)
            if (
                0 <= other_row < self.board_array.shape[0]
                and 0 <= other_col < self.board_array.shape[1]
            ):
                self.board_array[other_row, other_col, 3] += 1

    def relax_border_piece(self, row: int, col: int) -> None:
        if self.board_array[row, col, 0] == TYPE_JUNCTION:
            if row == 0:
                self.board_array[row, col, 1] = ORIENTATION_DOWN
                self.board_array[row, col, 2] = 1
            elif row == self.board_array.shape[0] - 1:
                self.board_array[row, col, 1] = ORIENTATION_UP
                self.board_array[row, col, 2] = 1
            elif col == 0:
                self.board_array[row, col, 1] = ORIENTATION_RIGHT
                self.board_array[row, col, 2] = 1
            elif col == self.board_array.shape[1] - 1:
                self.board_array[row, col, 1] = ORIENTATION_LEFT
                self.board_array[row, col, 2] = 1
        elif self.board_array[row, col, 0] == TYPE_CONNECTION:
            if row == 0 or row == self.board_array.shape[0] - 1:
                self.board_array[row, col, 1] = ORIENTATION_HORIZONTAL
                self.board_array[row, col, 2] = 1
            elif col == 0 or col == self.board_array.shape[1] - 1:
                self.board_array[row, col, 1] = ORIENTATION_VERTICAL
                self.board_array[row, col, 2] = 1
        elif self.board_array[row, col, 0] == TYPE_TURN:
            if row == 0 and col == 0:
                self.board_array[row, col, 1] = ORIENTATION_DOWN
                self.board_array[row, col, 2] = 1
            elif row == 0 and col == self.board_array.shape[1] - 1:
                self.board_array[row, col, 1] = ORIENTATION_LEFT
                self.board_array[row, col, 2] = 1
            elif row == self.board_array.shape[0] - 1 and col == 0:
                self.board_array[row, col, 1] = ORIENTATION_RIGHT
                self.board_array[row, col, 2] = 1
            elif (
                row == self.board_array.shape[0] - 1
                and col == self.board_array.shape[1] - 1
            ):
                self.board_array[row, col, 1] = ORIENTATION_UP
                self.board_array[row, col, 2] = 1
            elif row == 0:
                self.board_array[row, col, 4] = add_orientation(
                    self.board_array[row, col, 4], ORIENTATION_DOWN
                )
                self.board_array[row, col, 4] = add_orientation(
                    self.board_array[row, col, 4], ORIENTATION_LEFT
                )
                self.board_array[row, col, 2] = 2
            elif col == 0:
                self.board_array[row, col, 4] = add_orientation(
                    self.board_array[row, col, 4], ORIENTATION_DOWN
                )
                self.board_array[row, col, 4] = add_orientation(
                    self.board_array[row, col, 4], ORIENTATION_RIGHT
                )
                self.board_array[row, col, 2] = 2
            elif row == self.board_array.shape[0] - 1:
                self.board_array[row, col, 4] = add_orientation(
                    self.board_array[row, col, 4], ORIENTATION_UP
                )
                self.board_array[row, col, 4] = add_orientation(
                    self.board_array[row, col, 4], ORIENTATION_RIGHT
                )
                self.board_array[row, col, 2] = 2
            elif col == self.board_array.shape[1] - 1:
                self.board_array[row, col, 4] = add_orientation(
                    self.board_array[row, col, 4], ORIENTATION_UP
                )
                self.board_array[row, col, 4] = add_orientation(
                    self.board_array[row, col, 4], ORIENTATION_LEFT
                )
                self.board_array[row, col, 2] = 2
        elif self.board_array[row, col, 0] == TYPE_LOCK:
            for orientation in (
                ORIENTATION_UP,
                ORIENTATION_LEFT,
                ORIENTATION_RIGHT,
                ORIENTATION_DOWN,
            ):
                self.board_array[row, col, 4] = add_orientation(
                    self.board_array[row, col, 4], orientation
                )

            if row == 0:
                self.board_array[row, col, 4] = remove_orientation(
                    self.board_array[row, col, 4], ORIENTATION_UP
                )
            elif row == self.board_array.shape[0] - 1:
                self.board_array[row, col, 4] = remove_orientation(
                    self.board_array[row, col, 4], ORIENTATION_DOWN
                )
            if col == 0:
                self.board_array[row, col, 4] = remove_orientation(
                    self.board_array[row, col, 4], ORIENTATION_LEFT
                )
            elif col == self.board_array.shape[1] - 1:
                self.board_array[row, col, 4] = remove_orientation(
                    self.board_array[row, col, 4], ORIENTATION_RIGHT
                )
            self.board_array[row, col, 2] = 2

    def _fix_with_connections(
        self, row: int, col: int, connections: np.ndarray
    ) -> None:
        orientations = (
            (ORIENTATION_VERTICAL, ORIENTATION_HORIZONTAL)
            if self.board_array[row, col, 0] == TYPE_CONNECTION
            else (ORIENTATION_UP, ORIENTATION_LEFT, ORIENTATION_RIGHT, ORIENTATION_DOWN)
        )

        for orientation in orientations:
            connected = 0
            self.board_array[row, col, 1] = orientation
            for direction in connections:
                if self.can_receive(direction, row, col):
                    connected += 1
                    if connected == connections.shape[0]:
                        break

            if connected == connections.shape[0]:
                self.board_array[row, col, 1] = orientation
                self.board_array[row, col, 2] = 1
                self._mark_neighbors_as_more_constrained(row, col)
                break

    def _fix_with_void(self, row: int, col: int, void_directions: np.ndarray) -> None:
        orientations = (
            (ORIENTATION_VERTICAL, ORIENTATION_HORIZONTAL)
            if self.board_array[row, col, 0] == TYPE_CONNECTION
            else (ORIENTATION_UP, ORIENTATION_LEFT, ORIENTATION_RIGHT, ORIENTATION_DOWN)
        )

        for orientation in orientations:
            disconnected = 0
            self.board_array[row, col, 1] = orientation
            for direction in void_directions:
                if not self.can_receive(direction, row, col):
                    disconnected += 1
                    if disconnected == void_directions.shape[0]:
                        break

            if disconnected == void_directions.shape[0]:
                self.board_array[row, col, 1] = orientation
                self.board_array[row, col, 2] = 1
                self._mark_neighbors_as_more_constrained(row, col)
                break

    def _reduce_possibilities(
        self,
        row: int,
        col: int,
        directions: np.ndarray,
        expected: int,
        require_connection: bool,
    ) -> bool:
        mask = 0
        possibilities = 0
        for orientation in (
            ORIENTATION_UP,
            ORIENTATION_LEFT,
            ORIENTATION_RIGHT,
            ORIENTATION_DOWN,
        ):
            matches = 0
            self.board_array[row, col, 1] = orientation

            for direction in directions:
                can_receive = self.can_receive(direction, row, col)
                if (require_connection and can_receive) or (
                    not require_connection and not can_receive
                ):
                    matches += 1
                if matches == directions.shape[0]:
                    mask = add_orientation(mask, orientation)
                    possibilities += 1
                    break

            if possibilities == expected:
                break

        if self.board_array[row, col, 2] == 2:
            self.board_array[row, col, 4] = intersect_mask(
                mask, self.board_array[row, col, 4]
            )
        elif self.board_array[row, col, 2] == 0:
            self.board_array[row, col, 4] = mask
            self.board_array[row, col, 2] = 2

        self.board_array[row, col, 1] = orientations_from_mask(
            self.board_array[row, col, 4]
        )[0]

        if is_unique_mask(self.board_array[row, col, 4]):
            self.board_array[row, col, 2] = 1
            for direction in (DIRECTION_UP, DIRECTION_LEFT):
                other_row, other_col = DIRECTION_OPERATIONS[direction](row, col)
                if (
                    0 <= other_row < self.board_array.shape[0]
                    and 0 <= other_col < self.board_array.shape[1]
                ):
                    if self.board_array[other_row, other_col, 2] != 1:
                        self.relax_piece_with_dependencies(other_row, other_col)
            return True
        return False

    def relax_piece_with_dependencies(self, row: int, col: int) -> None:
        if self.board_array[row, col, 2] == 1:
            return

        connections = []
        void_directions = []
        for direction in (
            DIRECTION_UP,
            DIRECTION_LEFT,
            DIRECTION_RIGHT,
            DIRECTION_DOWN,
        ):
            other_row, other_col = DIRECTION_OPERATIONS[direction](row, col)
            if (
                0 <= other_row < self.board_array.shape[0]
                and 0 <= other_col < self.board_array.shape[1]
            ):
                if self.board_array[other_row, other_col, 2] == 1:
                    neighbor_direction = inverse_direction(direction)
                    if self.can_emit(neighbor_direction, other_row, other_col):
                        connections.append(neighbor_direction)
                    else:
                        void_directions.append(neighbor_direction)
            else:
                void_directions.append(inverse_direction(direction))

        connections = np.array(connections, dtype=np.uint8)
        void_directions = np.array(void_directions, dtype=np.uint8)
        fixed = False

        tile_type = self.board_array[row, col, 0]
        if tile_type == TYPE_JUNCTION:
            if connections.shape[0] == 3:
                self._fix_with_connections(row, col, connections)
                fixed = True
            elif connections.shape[0] == 2:
                fixed = self._reduce_possibilities(row, col, connections, 2, True)
            elif connections.shape[0] == 1:
                fixed = self._reduce_possibilities(row, col, connections, 3, True)
        elif tile_type == TYPE_CONNECTION:
            if connections.shape[0] in (1, 2):
                self._fix_with_connections(row, col, connections)
                fixed = True
        elif tile_type == TYPE_TURN:
            if connections.shape[0] == 2:
                self._fix_with_connections(row, col, connections)
                fixed = True
            elif connections.shape[0] == 1:
                fixed = self._reduce_possibilities(row, col, connections, 2, True)
        elif tile_type == TYPE_LOCK and connections.shape[0] == 1:
            self._fix_with_connections(row, col, connections)
            fixed = True

        if not fixed:
            if tile_type == TYPE_JUNCTION and void_directions.shape[0] == 1:
                self._fix_with_void(row, col, void_directions)
                fixed = True
            elif tile_type == TYPE_TURN:
                if void_directions.shape[0] == 2:
                    self._fix_with_void(row, col, void_directions)
                    fixed = True
                elif void_directions.shape[0] == 1:
                    self._reduce_possibilities(row, col, void_directions, 2, False)
            elif tile_type == TYPE_LOCK:
                if void_directions.shape[0] == 3:
                    self._fix_with_void(row, col, void_directions)
                    fixed = True
                elif void_directions.shape[0] == 2:
                    self._reduce_possibilities(row, col, void_directions, 2, False)
                elif void_directions.shape[0] == 1:
                    self._reduce_possibilities(row, col, void_directions, 3, False)
            elif tile_type == TYPE_CONNECTION and void_directions.shape[0] in (1, 2):
                self._fix_with_void(row, col, void_directions)
                fixed = True

        if fixed:
            for direction in (DIRECTION_UP, DIRECTION_LEFT):
                other_row, other_col = DIRECTION_OPERATIONS[direction](row, col)
                if (
                    0 <= other_row < self.board_array.shape[0]
                    and 0 <= other_col < self.board_array.shape[1]
                ):
                    if self.board_array[other_row, other_col, 2] != 1:
                        self.relax_piece_with_dependencies(other_row, other_col)

    def preprocess(self, bypass_border: bool = False) -> int:
        rows = self.board_array.shape[0]
        columns = self.board_array.shape[1]

        if not bypass_border:
            for row in range(rows):
                for col in range(columns):
                    if row == 0 or row == rows - 1 or col == 0 or col == columns - 1:
                        self.relax_border_piece(row, col)

        fixed = 0
        change = 1
        while change != 0:
            change = 0
            for row in range(rows):
                for col in range(columns):
                    if self.board_array[row, col, 2] != 1:
                        self.relax_piece_with_dependencies(row, col)
                    else:
                        fixed += 1

        self.fixed_number = fixed
        return fixed

    @staticmethod
    def _build_matrix(lines: list[str]) -> np.ndarray:
        board_size = len(lines)
        matrix = np.zeros((board_size, board_size, 5), dtype=np.uint8)
        for row, line in enumerate(lines):
            for col, piece_string in enumerate(line.split()):
                piece = piece_from_string(piece_string)
                matrix[row, col, 0] = piece[0]
                matrix[row, col, 1] = piece[1]
        return matrix

    @classmethod
    def from_lines(cls, lines: list[str]):
        return cls(cls._build_matrix(lines))

    @classmethod
    def build_preprocessing_story(cls, lines: list[str]) -> list[tuple[str, str]]:
        board = cls.__new__(cls)
        board.board_array = cls._build_matrix(lines)
        board.fixed_number = 0

        constants.PIECE_COUNT = board.board_array.shape[0] * board.board_array.shape[1]

        story = [("Raw input", copy.deepcopy(board).to_debug_string())]

        board.preprocess(bypass_border=False)
        story.append(
            ("After border constraints", copy.deepcopy(board).to_debug_string())
        )

        previous_fixed_number = board.fixed_number
        iteration = 1
        while True:
            current_fixed_number = board.preprocess(bypass_border=True)
            if current_fixed_number == previous_fixed_number:
                break
            story.append(
                (
                    f"Propagation round {iteration}",
                    copy.deepcopy(board).to_debug_string(),
                )
            )
            previous_fixed_number = current_fixed_number
            iteration += 1

        story.append(
            ("Preprocessing stabilized", copy.deepcopy(board).to_debug_string())
        )
        return story

    @staticmethod
    def parse_instance():
        lines = sys.stdin.readlines()
        return Board.from_lines(lines)
