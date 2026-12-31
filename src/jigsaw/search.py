"""Search of difficult puzzles, with simulated annealing.

A state is a puzzle with one solution, connected, given by the sides of its inner edges. A move
changes a few sides. The puzzles with several solutions are rejected.
"""

from __future__ import annotations

from collections.abc import Iterator

import numba as nb
import numpy as np

from .board import Board
from .puzzle import Puzzle
from .solver import Tables, piece_codes, tables, unique_difficulty


@nb.njit(cache=True)
def _acceptable(sides, min_shapes, t):
    # Enough different shapes, and all the pieces are linked by the tabs?
    codes = piece_codes(sides, t)
    if len(np.unique(t.shape[codes])) < min_shapes:
        return False
    n = len(codes)
    group = np.arange(n)
    for e in range(len(sides)):
        if sides[e]:
            i = t.edge_cell[e]
            a, b = group[i], group[t.neighbor[i, t.edge_side[e]]]
            group[group == b] = a
    return bool(np.all(group == group[0]))


@nb.njit(cache=True)
def _anneal(seed, max_stall, min_shapes, start_temperature, end_temperature, cooling, t):
    np.random.seed(seed)
    n_edges = len(t.edge_cell)
    sides, value = np.zeros(n_edges, np.int64), 0.0
    while value == 0:
        for e in range(n_edges):
            sides[e] = 0 if np.random.random() < 0.35 else np.random.randint(1, t.base)
        if _acceptable(sides, min_shapes, t):
            value = unique_difficulty(sides, t)

    best, best_value = sides.copy(), value
    temperature, stall = start_temperature, 0
    while stall < max_stall:
        stall += 1
        temperature = max(end_temperature, cooling * temperature)
        new = sides.copy()
        n_changes = 1 + (np.random.random() < 0.5) + (np.random.random() < 0.2)
        for _ in range(n_changes):
            e = np.random.randint(n_edges)
            if np.random.random() < 0.3:
                other = np.random.randint(n_edges)
                new[e], new[other] = new[other], new[e]
            else:
                new[e] = np.random.randint(t.base)
        if np.all(new == sides) or not _acceptable(new, min_shapes, t):
            continue
        new_value = unique_difficulty(new, t)
        if new_value == 0:
            continue
        gain = np.log(new_value / value)
        if gain >= 0 or np.random.random() < np.exp(gain / temperature):
            sides, value = new, new_value
        if value > 1.0001 * best_value:
            best, best_value, stall = sides.copy(), value, 0
    return best, best_value


def anneal(
    board: Board,
    shifted: bool,
    seed: int,
    *,
    max_stall: int = 1500,
    min_shapes: int = 1,
    temperatures: tuple[float, float] = (0.5, 0.03),
    cooling: float = 0.998,
) -> tuple[Puzzle, float]:
    """One run of simulated annealing. Return a puzzle and its difficulty.

    The energy is ``-log(difficulty)``. The run stops after ``max_stall`` moves without progress.
    """
    t: Tables = tables(board, shifted)
    sides, value = _anneal(seed, max_stall, min_shapes, *temperatures, cooling, t)
    return Puzzle(board, tuple(int(a) for a in sides), shifted), value


def search(board: Board, shifted: bool, seeds, **options) -> Iterator[tuple[Puzzle, float]]:
    """Run the annealing for several seeds, and yield each new record."""
    record = 0.0
    for seed in seeds:
        puzzle, value = anneal(board, shifted, seed, **options)
        if value > record:
            record = value
            yield puzzle, value
