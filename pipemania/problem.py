"""Search problem definition for Pipe Mania."""

from __future__ import annotations

import copy

import numpy as np

from search import Node, Problem, depth_first_tree_search

from . import constants
from .board import Board, select_next_branch_cell
from .constants import DIRECTION_OPERATIONS
from .logic import directions_from_piece


class PipeManiaState:
    """State wrapper compatible with the provided search utilities."""

    state_id = np.uint16(0)

    def __init__(self, board: Board):
        self.board = board
        self.id = PipeManiaState.state_id
        PipeManiaState.state_id += 1

    def __lt__(self, other) -> bool:
        return self.id < other.id


class PipeMania(Problem):
    """Pipe Mania search problem with aggressive preprocessing."""

    def __init__(self, board: Board):
        self.initial = PipeManiaState(board)

    def actions(self, state: PipeManiaState):
        actions = []
        cell = select_next_branch_cell(state)
        if cell is None:
            return actions

        row, col = cell
        for orientation in state.board.piece_actions(row, col):
            actions.append((row, col, orientation))
        return actions

    def result(self, state: PipeManiaState, action):
        new_state = copy.deepcopy(state)
        new_state.board.board_array[action[0], action[1], 1] = action[2]
        new_state.board.board_array[action[0], action[1], 2] = 1

        last_fixed_number = new_state.board.fixed_number
        current = new_state.board.preprocess(bypass_border=True)
        while last_fixed_number != current:
            last_fixed_number = current
            current = new_state.board.preprocess(bypass_border=True)

        return new_state

    def goal_test(self, state: PipeManiaState):
        if constants.PIECE_COUNT != state.board.fixed_number:
            return False

        visited = np.zeros(state.board.board_array.shape[:2], dtype=np.uint8)
        board_shape = state.board.board_array.shape
        queue = [(0, 0)]
        visited[0, 0] = 1

        while queue:
            row, col = queue.pop(0)
            piece_type = state.board.board_array[row, col, 0]
            orientation = state.board.board_array[row, col, 1]
            for direction in directions_from_piece(piece_type, orientation):
                other_row, other_col = DIRECTION_OPERATIONS[direction](row, col)
                if not (
                    0 <= other_row < board_shape[0] and 0 <= other_col < board_shape[1]
                ):
                    return False
                if not state.board.can_receive(direction, other_row, other_col):
                    return False
                if visited[other_row, other_col] == 0:
                    visited[other_row, other_col] = 1
                    queue.append((other_row, other_col))

        return np.sum(visited) == constants.PIECE_COUNT

    def h(self, node: Node):
        return constants.PIECE_COUNT - node.state.board.fixed_number


def solve(board: Board):
    problem = PipeMania(board)
    return depth_first_tree_search(problem)
