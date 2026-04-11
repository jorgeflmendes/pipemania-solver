"""Public package interface for the Pipe Mania solver."""

from .board import Board
from .cli import main
from .problem import PipeMania, PipeManiaState, solve

__all__ = ["Board", "PipeMania", "PipeManiaState", "main", "solve"]
