"""Pieces and puzzles.

A side of a piece is an integer. With **centered** tabs, there are three possible sides:

    0 flat    1 tab    2 hole

With **shifted** tabs, there are five of them. The left and the right are the ones of someone
who stands in the piece, and looks at the side:

    0 flat    1 tab on the left    2 tab on the right    3 hole on the left    4 hole on the right

A tab on the left goes in a hole on the right. If we flip a piece, left and right are exchanged.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from functools import cached_property

import numpy as np

from .board import Board

# MATE[shifted][a]: the side which fits in the side a. FLIP[shifted][a]: the side a, flipped.
MATE = {False: (0, 2, 1), True: (0, 4, 3, 2, 1)}
FLIP = {False: (0, 1, 2), True: (0, 2, 1, 4, 3)}


def orientations(piece: tuple[int, ...], shifted: bool) -> set[tuple[int, ...]]:
    """All the ways to place a piece: rotations, and rotations of the flipped piece."""
    flipped = tuple(FLIP[shifted][a] for a in reversed(piece))
    return {p[k:] + p[:k] for p in (piece, flipped) for k in range(len(piece))}


@dataclass(frozen=True)
class Puzzle:
    """A puzzle, given by its solution: ``sides`` contains one integer per inner edge.

    The order is the one of ``board.edges``, and the edge is seen from the first cell.
    """

    board: Board
    sides: tuple[int, ...]
    shifted: bool

    @classmethod
    def from_string(cls, board: Board, text: str, shifted: bool) -> Puzzle:
        sides = tuple(int(a) for a in text)
        if len(sides) != len(board.edges):
            raise ValueError(f"expected {len(board.edges)} sides, got {len(sides)}")
        if max(sides) >= len(MATE[shifted]):
            raise ValueError("unknown side")
        return cls(board, sides, shifted)

    def __str__(self) -> str:
        return "".join(map(str, self.sides))

    @cached_property
    def pieces(self) -> tuple[tuple[int, ...], ...]:
        """The pieces, as they are in the solution. The sides on the frame are flat."""
        board = self.board
        pieces = np.zeros((len(board), board.n_sides), dtype=int)
        for (i, s), a in zip(board.edges, self.sides, strict=True):
            pieces[i, s] = a
            pieces[board.neighbor[i, s], board.neighbor_side[i, s]] = MATE[self.shifted][a]
        return tuple(tuple(int(a) for a in piece) for piece in pieces)

    @cached_property
    def shapes(self) -> Counter:
        """The number of copies of each shape. Two pieces have the same shape if they are equal
        after a rotation, or a flip."""
        return Counter(min(orientations(piece, self.shifted)) for piece in self.pieces)

    def is_connected(self) -> bool:
        """Do the tabs link all the pieces?"""
        reached = {0}
        for _ in self.pieces:
            for (i, s), a in zip(self.board.edges, self.sides, strict=True):
                j = int(self.board.neighbor[i, s])
                if a and (i in reached or j in reached):
                    reached |= {i, j}
        return len(reached) == len(self.board)

    def images(self) -> set[tuple[tuple[int, ...], ...]]:
        """The solution, seen after all the symmetries of the board."""
        found = set()
        for cells, sides, reflected in self.board.symmetries:
            image = np.zeros_like(sides)
            for i, piece in enumerate(self.pieces):
                for s, a in enumerate(piece):
                    image[cells[i], sides[i, s]] = FLIP[self.shifted][a] if reflected else a
            found.add(tuple(tuple(int(a) for a in piece) for piece in image))
        return found
