"""Command-line entrypoint."""

from __future__ import annotations

from .board import Board
from .problem import solve


def main() -> None:
    board = Board.parse_instance()
    node = solve(board)
    print(node.state.board, end="")
