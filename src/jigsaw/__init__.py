"""Jigsaw puzzles with few pieces, one solution, and a lot of ways to be wrong."""

from .board import BOARDS, Board
from .puzzle import Puzzle
from .solver import Result, difficulty, is_unique, solve

__version__ = "1.0.0"
__all__ = ["BOARDS", "Board", "Puzzle", "Result", "difficulty", "is_unique", "solve"]
