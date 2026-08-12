"""Search integration and solved-board validation for Pipe Mania."""

from __future__ import annotations

from typing import TypeAlias

import numpy as np

from support.search import Node, Problem

from .board import (
    Board,
    BoardArray,
    RollbackMarker,
    select_next_branch_cell,
)
from .constants import (
    DIRECTION_BIT,
    OPEN_EDGE_MASK_LOOKUP,
    CellField,
    CellStatus,
    Direction,
)

Action: TypeAlias = tuple[int, int, int]


def _is_connected_board(board_array: BoardArray) -> bool:
    """Return whether a fully oriented board is leak-free and fully connected."""
    rows, columns = board_array.shape[:2]
    open_edges = OPEN_EDGE_MASK_LOOKUP[
        board_array[:, :, CellField.PIECE_TYPE],
        board_array[:, :, CellField.ORIENTATION],
    ]

    # Edge agreement is a natural batch operation: each internal edge must be
    # opened by both adjacent cells or by neither, and no edge may leave the
    # board.  The checks below retain the domain names while eliminating the
    # per-cell Python loop from solved-board validation.
    up_bit = DIRECTION_BIT[Direction.UP]
    down_bit = DIRECTION_BIT[Direction.DOWN]
    left_bit = DIRECTION_BIT[Direction.LEFT]
    right_bit = DIRECTION_BIT[Direction.RIGHT]
    if (
        np.any(open_edges[0, :] & up_bit)
        or np.any(open_edges[-1, :] & down_bit)
        or np.any(open_edges[:, 0] & left_bit)
        or np.any(open_edges[:, -1] & right_bit)
    ):
        return False

    opens_right = (open_edges[:, :-1] & right_bit) != 0
    next_opens_left = (open_edges[:, 1:] & left_bit) != 0
    if np.any(opens_right != next_opens_left):
        return False

    opens_down = (open_edges[:-1, :] & down_bit) != 0
    next_opens_up = (open_edges[1:, :] & up_bit) != 0
    if np.any(opens_down != next_opens_up):
        return False

    visited = np.zeros(rows * columns, dtype=bool)
    visited[0] = True
    flat_edges = open_edges.reshape(-1)
    stack = [0]
    pop = stack.pop
    push = stack.append
    while stack:
        index = pop()
        edges = flat_edges[index]
        if edges & up_bit and not visited[index - columns]:
            visited[index - columns] = True
            push(index - columns)
        if edges & down_bit and not visited[index + columns]:
            visited[index + columns] = True
            push(index + columns)
        if edges & left_bit and not visited[index - 1]:
            visited[index - 1] = True
            push(index - 1)
        if edges & right_bit and not visited[index + 1]:
            visited[index + 1] = True
            push(index + 1)

    return bool(visited.all())


class PipeManiaState:
    """A board wrapper compatible with the course-provided ``search`` module."""

    __slots__ = ("board", "id")

    next_id = 0

    def __init__(self, board: Board):
        self.board = board
        self.id = PipeManiaState.next_id
        PipeManiaState.next_id += 1

    def __lt__(self, other: PipeManiaState) -> bool:
        return self.id < other.id


class PipeMania(Problem):
    """Compatibility adapter exposing the board through the generic API."""

    def __init__(self, board: Board):
        self.initial = PipeManiaState(board)

    def actions(self, state: PipeManiaState) -> list[Action]:
        position = select_next_branch_cell(state.board)
        if position is None:
            return []
        row, column = position
        return [
            (row, column, int(orientation))
            for orientation in state.board.piece_actions(row, column)
        ]

    def result(self, state: PipeManiaState, action: Action) -> PipeManiaState:
        board = state.board.clone()
        row, column, orientation = action
        board.orientations[row, column] = orientation
        board.status[row, column] = CellStatus.FIXED
        board.propagate_until_stable()
        return PipeManiaState(board)

    def goal_test(self, state: PipeManiaState) -> bool:
        return (
            not state.board.has_contradiction
            and state.board.fixed_number == state.board.rows * state.board.columns
            and _is_connected_board(state.board.board_array)
        )

    def h(self, node: Node) -> int:
        board = node.state.board
        return board.rows * board.columns - board.fixed_number


def solve(board: Board) -> Node | None:
    """Solve the board with depth-first search and in-place branch rollback."""

    def is_goal(candidate: Board) -> bool:
        return (
            not candidate.has_contradiction
            and candidate.fixed_number == candidate.rows * candidate.columns
            and _is_connected_board(candidate.board_array)
        )

    def search(candidate: Board) -> Board | None:
        if candidate.has_contradiction:
            return None
        if is_goal(candidate):
            return candidate

        position = select_next_branch_cell(candidate)
        if position is None:
            return None
        row, column = position
        index = row * candidate.columns + column

        # Reverse order matches the last-action-first order of the original
        # generic depth-first implementation.
        # Keep the assignment's historical branch order.  MRV and degree
        # already select a high-impact cell; changing value order can make the
        # first valid solution differ from the reference output.
        for orientation in reversed(candidate.piece_actions(row, column)):
            marker: RollbackMarker = candidate.begin_transaction()
            candidate._record_change(index)
            candidate.orientations_flat[index] = orientation
            candidate.status_flat[index] = CellStatus.FIXED
            candidate.propagate_until_stable()

            solution = search(candidate)
            if solution is not None:
                return solution
            candidate.rollback(marker)
        return None

    board.trail = []
    solution = search(board)
    if solution is None:
        return None
    solution.trail = None
    return Node(PipeManiaState(solution))
