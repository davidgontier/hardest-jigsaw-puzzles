"""Boards made of squares or of regular hexagons.

The sides of a cell are numbered counterclockwise. The side ``s`` of the cell ``i`` touches the
side ``neighbor_side[i, s]`` of the cell ``neighbor[i, s]``, or the frame if this number is -1.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property

import numpy as np

SQUARE_STEPS = ((0, 1), (-1, 0), (0, -1), (1, 0))
HEXAGON_STEPS = ((1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1))


@dataclass(frozen=True)
class Board:
    """A list of cells ``(x, y)``. For the hexagons, these are axial coordinates."""

    cells: tuple[tuple[int, int], ...]
    n_sides: int

    @classmethod
    def rectangle(cls, n_rows: int, n_columns: int) -> Board:
        return cls(tuple((x, y) for y in range(n_rows) for x in range(n_columns)), 4)

    @classmethod
    def hexagons(cls, rows) -> Board:
        """Rows of hexagons, from bottom to top. Each row is a range of integers.

        The hexagon ``x`` of a row touches the hexagons ``x - 1`` and ``x`` of the next row.
        """
        return cls(tuple((x, y) for y, row in enumerate(rows) for x in row), 6)

    def __len__(self) -> int:
        return len(self.cells)

    @cached_property
    def _neighbors(self) -> tuple[np.ndarray, np.ndarray]:
        steps = SQUARE_STEPS if self.n_sides == 4 else HEXAGON_STEPS
        index = {cell: i for i, cell in enumerate(self.cells)}
        neighbor = np.full((len(self), self.n_sides), -1)
        neighbor_side = np.full((len(self), self.n_sides), -1)
        for i, (x, y) in enumerate(self.cells):
            for s, (dx, dy) in enumerate(steps):
                j = index.get((x + dx, y + dy), -1)
                if j >= 0:
                    neighbor[i, s] = j
                    neighbor_side[i, s] = (s + self.n_sides // 2) % self.n_sides
        return neighbor, neighbor_side

    @property
    def neighbor(self) -> np.ndarray:
        return self._neighbors[0]

    @property
    def neighbor_side(self) -> np.ndarray:
        return self._neighbors[1]

    @cached_property
    def edges(self) -> tuple[tuple[int, int], ...]:
        """The inner edges, as pairs (cell, side), seen from the cell with the smallest index."""
        return tuple(
            (i, s) for i in range(len(self)) for s in range(self.n_sides) if self.neighbor[i, s] > i
        )

    @cached_property
    def symmetries(self) -> tuple[tuple[np.ndarray, np.ndarray, bool], ...]:
        """The rotations and reflections which preserve the board.

        A symmetry is ``(cells, sides, reflected)``: the side ``s`` of the cell ``i`` goes to the
        side ``sides[i, s]`` of the cell ``cells[i]``.
        """
        # A symmetry is known once we know the image of one side of one cell.
        found = [
            image
            for reflected in (False, True)
            for cell in range(len(self))
            for turn in range(self.n_sides)
            if (image := self._extend(cell, turn, reflected)) is not None
        ]
        return tuple(found)

    def _extend(self, cell: int, turn: int, reflected: bool):
        # The cells do not rotate with respect to each other: all of them have the same turn.
        sign = -1 if reflected else 1
        sides = (turn + sign * np.arange(self.n_sides)) % self.n_sides
        cells = np.full(len(self), -1)
        cells[0] = cell
        stack = [0]
        while stack:
            i = stack.pop()
            for s in range(self.n_sides):
                j, image = self.neighbor[i, s], self.neighbor[cells[i], sides[s]]
                if (j < 0) != (image < 0):
                    return None
                if j < 0:
                    continue
                if cells[j] < 0:
                    cells[j] = image
                    stack.append(j)
                elif cells[j] != image:
                    return None
        return cells, np.tile(sides, (len(self), 1)), reflected

    @cached_property
    def centers(self) -> np.ndarray:
        """The centers of the cells, whose sides have length 1."""
        xy = np.array(self.cells, dtype=float)
        if self.n_sides == 4:
            return xy
        return np.column_stack([np.sqrt(3) * (xy[:, 0] + xy[:, 1] / 2), 1.5 * xy[:, 1]])

    @cached_property
    def corners(self) -> np.ndarray:
        """Array (cell, corner, 2): the side ``s`` goes from the corner ``s`` to ``s + 1``."""
        n = self.n_sides
        first = np.pi / 4 if n == 4 else -np.pi / 6
        angles = first + 2 * np.pi * np.arange(n) / n
        radius = 1 / (2 * np.sin(np.pi / n))
        circle = radius * np.column_stack([np.cos(angles), np.sin(angles)])
        return self.centers[:, None, :] + circle


BOARDS = {
    "3x3": Board.rectangle(3, 3),
    "3x4": Board.rectangle(3, 4),
    "3x5": Board.rectangle(3, 5),
    "hexagons-5": Board.hexagons([range(0, 2), range(-1, 2)]),
    "hexagons-7": Board.hexagons([range(0, 3), range(-1, 3)]),
    "hexagons-8": Board.hexagons([range(4), range(4)]),
    "hexagons-9": Board.hexagons([range(3), range(3), range(3)]),
    "hexagons-10": Board.hexagons([range(4), range(3), range(2), range(1)]),
}
