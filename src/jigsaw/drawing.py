"""Pictures of the puzzles, with matplotlib."""

from __future__ import annotations

import numpy as np

from .puzzle import Puzzle, orientations
from .shapes import border_path, frame_path, piece_path, polygon

COLORS = (
    "#e8a87c", "#85b8cb", "#c9d68f", "#d7a3c7", "#f2d479", "#9fc7a5", "#b3a6d9", "#e58f8f",
    "#b5afa6", "#7fc4bd", "#d9c2a0", "#8fa6d6", "#c98f5a", "#b8c4cc", "#e6b8b0",
)  # fmt: skip
STYLE = {"edgecolor": "#222222", "linewidth": 1.4, "joinstyle": "round"}


def shape_indices(puzzle: Puzzle) -> list[int]:
    """The index of the shape of each piece, in the order of the cells."""
    names = {}
    return [
        names.setdefault(min(orientations(piece, puzzle.shifted)), len(names))
        for piece in puzzle.pieces
    ]


def draw_solution(ax, puzzle: Puzzle, *, letters: bool = True) -> None:
    """The solution. Two pieces with the same color have the same shape."""
    board = puzzle.board
    for i, k in enumerate(shape_indices(puzzle)):
        path = piece_path(board.corners[i], puzzle.pieces[i], puzzle.shifted)
        ax.fill(*polygon(board.corners[i, 0], path).T, facecolor=COLORS[k], **STYLE)
        if letters:
            ax.text(*board.centers[i], chr(65 + k), ha="center", va="center", fontsize=12)
    ax.set_aspect("equal")
    ax.axis("off")


def draw_challenge(ax, puzzle: Puzzle, *, columns: int = 5, seed: int = 0) -> None:
    """The pieces in a random order, turned at random, and the empty frame: no spoiler."""
    rng = np.random.default_rng(seed)
    board = puzzle.board
    corners = board.corners[0] - board.centers[0]
    step = np.array([1.6, 1.6] if board.n_sides == 4 else [2.25, 2.45])
    n_rows = -(-len(board) // columns)
    for place, i in enumerate(rng.permutation(len(board))):
        choices = sorted(orientations(puzzle.pieces[i], puzzle.shifted))
        piece = choices[rng.integers(len(choices))]
        center = step * np.array([place % columns, n_rows - 1 - place // columns])
        path = piece_path(corners, piece, puzzle.shifted)
        ax.fill(*(polygon(corners[0], path) + center).T, facecolor="#e3c79f", **STYLE)

    border = polygon(*border_path(board, margin=0.35, radius=0.4))
    low, high = border.min(axis=0), border.max(axis=0)
    left, middle = step[0] * (columns - 0.1), step[1] * (n_rows - 1) / 2
    move = np.array([left - low[0], middle - (low[1] + high[1]) / 2])
    ax.fill(*(border + move).T, facecolor="#b98d5e", **STYLE)
    ax.fill(*(frame_path(board) + move).T, facecolor="#f4f1ec", **STYLE)
    ax.set_aspect("equal")
    ax.axis("off")
