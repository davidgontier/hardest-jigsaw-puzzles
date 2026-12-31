"""All the puzzles of a small board.

We list all the ways to choose the inner edges, and we group the ones with the same set of pieces.
A puzzle has only one solution if and only if its group contains nothing but the images of this
solution under the symmetries of the board.

The set of pieces is encoded by a sum of random 64-bit integers, one per shape: two sets are equal
if and only if the sums are equal, up to an accidental collision. Such a collision is very
unlikely, and each unique puzzle is then confirmed by the solver.
"""

from __future__ import annotations

from typing import NamedTuple

import numba as nb
import numpy as np

from .board import Board
from .puzzle import Puzzle
from .solver import orbit_size, piece_codes, tables, unique_difficulty


@nb.njit(cache=True)
def _decode(x, n_edges, base):
    sides = np.zeros(n_edges, np.int64)
    for e in range(n_edges):
        sides[e] = x % base
        x //= base
    return sides


@nb.njit(cache=True, parallel=True)
def _all_keys(total, random, t):
    keys = np.empty(total, np.uint64)
    n_edges = len(t.edge_cell)
    for x in nb.prange(total):
        key = np.uint64(0)
        for code in piece_codes(_decode(x, n_edges, t.base), t):
            key += random[t.shape[code]]
        keys[x] = key
    return keys


@nb.njit(cache=True)
def _small_groups(keys, max_size):
    # keys is sorted
    selected, sizes = [], []
    start = 0
    for x in range(1, len(keys) + 1):
        if x == len(keys) or keys[x] != keys[start]:
            if x - start <= max_size:
                selected.append(keys[start])
                sizes.append(x - start)
            start = x
    return np.array(selected), np.array(sizes)


@nb.njit(cache=True)
def _representatives(keys, selected):
    first = np.full(len(selected), -1)
    for x in range(len(keys)):
        k = np.searchsorted(selected, keys[x])
        if k < len(selected) and selected[k] == keys[x] and first[k] < 0:
            first[k] = x
    return first


@nb.njit(cache=True, parallel=True)
def _measure(first, sizes, t):
    n_edges = len(t.edge_cell)
    values, n_shapes = np.zeros(len(first)), np.zeros(len(first), np.int64)
    for k in nb.prange(len(first)):
        sides = _decode(first[k], n_edges, t.base)
        if orbit_size(sides, t) == sizes[k]:
            values[k] = unique_difficulty(sides, t)
            n_shapes[k] = len(np.unique(t.shape[piece_codes(sides, t)]))
    return values, n_shapes


class Enumeration(NamedTuple):
    total: int  # number of ways to choose the inner edges
    unique: int  # number of sets of pieces with one solution
    all_different: int  # the same, when all the pieces are different
    hardest: Puzzle
    difficulty: float


def enumerate_puzzles(board: Board, shifted: bool) -> Enumeration:
    """List all the puzzles with one solution, and find the hardest one. This needs about
    ``16 * base**n_edges`` bytes of memory."""
    t = tables(board, shifted)
    total = t.base ** len(board.edges)
    random = np.random.default_rng(0).integers(0, 2**64, len(t.orientations), dtype=np.uint64)
    keys = _all_keys(total, random, t)
    selected, sizes = _small_groups(np.sort(keys), len(board.symmetries))
    first = _representatives(keys, selected)
    del keys
    values, n_shapes = _measure(first, sizes, t)
    best = int(np.argmax(values))
    sides = _decode(first[best], len(board.edges), t.base)
    return Enumeration(
        total,
        int(np.sum(values > 0)),
        int(np.sum(n_shapes == len(board))),
        Puzzle(board, tuple(int(a) for a in sides), shifted),
        float(values[best]),
    )
