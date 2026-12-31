"""Exact solver, and measure of difficulty.

The solver looks at each empty cell (how many pieces fit there?) and at each remaining piece (how
many places are possible?), and always plays where there is the smallest number of choices. It
explores the whole tree. The **difficulty** is the number of pieces placed during this search,
divided by the number of solutions that we get from a single one with the symmetries of the board.
"""

from __future__ import annotations

from functools import cache
from typing import NamedTuple

import numba as nb
import numpy as np

from .board import Board
from .puzzle import FLIP, MATE, Puzzle, orientations


class Tables(NamedTuple):
    """Everything the compiled code needs to know about a board. A piece is encoded by the integer
    sum_s side(s) * base**s."""

    base: int
    neighbor: np.ndarray  # (cell, side)
    neighbor_side: np.ndarray  # (cell, side)
    edge_cell: np.ndarray  # (edge,)
    edge_side: np.ndarray  # (edge,)
    mate: np.ndarray  # (value,)
    digits: np.ndarray  # (code, side)
    shape: np.ndarray  # (code,): index of the shape
    orientations: np.ndarray  # (shape, k): codes, completed by -1
    symmetry_edge: np.ndarray  # (symmetry, edge)
    symmetry_value: np.ndarray  # (symmetry, edge, value)


@cache
def tables(board: Board, shifted: bool) -> Tables:
    base, k = len(MATE[shifted]), board.n_sides
    powers = base ** np.arange(k)
    digits = (np.arange(base**k)[:, None] // powers) % base
    shape = np.full(base**k, -1)
    lists = []
    for code in range(base**k):
        if shape[code] < 0:
            codes = sorted(int(np.dot(p, powers)) for p in _orientations(digits[code], shifted))
            shape[codes] = len(lists)
            lists.append(codes)
    table = np.full((len(lists), 2 * k), -1)
    for t, codes in enumerate(lists):
        table[t, : len(codes)] = codes

    edges = np.array(board.edges)
    index = {edge: e for e, edge in enumerate(board.edges)}
    mate, flip = np.array(MATE[shifted]), np.array(FLIP[shifted])
    symmetry_edge = np.zeros((len(board.symmetries), len(edges)), dtype=int)
    symmetry_value = np.zeros((len(board.symmetries), len(edges), base), dtype=int)
    for a, (cells, sides, reflected) in enumerate(board.symmetries):
        for e, (i, s) in enumerate(board.edges):
            i2, s2 = int(cells[i]), int(sides[i, s])
            value = flip if reflected else np.arange(base)
            if (i2, s2) not in index:  # the image is seen from the other cell
                i2, s2 = int(board.neighbor[i2, s2]), int(board.neighbor_side[i2, s2])
                value = mate[value]
            symmetry_edge[a, e] = index[i2, s2]
            symmetry_value[a, e] = value
    return Tables(
        base,
        board.neighbor,
        board.neighbor_side,
        edges[:, 0],
        edges[:, 1],
        mate,
        digits,
        shape,
        table,
        symmetry_edge,
        symmetry_value,
    )


def _orientations(piece, shifted):
    return orientations(tuple(int(a) for a in piece), shifted)


@nb.njit(cache=True)
def piece_codes(sides, t):
    """The codes of the pieces of a puzzle."""
    codes = np.zeros(t.neighbor.shape[0], np.int64)
    for e in range(len(sides)):
        i, s = t.edge_cell[e], t.edge_side[e]
        codes[i] += sides[e] * t.base**s
        codes[t.neighbor[i, s]] += t.mate[sides[e]] * t.base ** t.neighbor_side[i, s]
    return codes


@nb.njit(cache=True)
def orbit_size(sides, t):
    """The number of different images of a solution under the symmetries of the board."""
    n_symmetries, fixed = t.symmetry_edge.shape[0], 0
    for a in range(n_symmetries):
        same = True
        for e in range(len(sides)):
            if sides[t.symmetry_edge[a, e]] != t.symmetry_value[a, e, sides[e]]:
                same = False
                break
        fixed += same
    return n_symmetries // fixed


@nb.njit(cache=True)
def _popcount(x):
    x = x - ((x >> np.uint64(1)) & np.uint64(0x5555555555555555))
    x = (x & np.uint64(0x3333333333333333)) + ((x >> np.uint64(2)) & np.uint64(0x3333333333333333))
    x = (x + (x >> np.uint64(4))) & np.uint64(0x0F0F0F0F0F0F0F0F)
    return np.int64((x * np.uint64(0x0101010101010101)) >> np.uint64(56))


@nb.njit(cache=True)
def _fewest_choices(domain, of_shape, used, copies):
    """Where to play: a cell (cell, -1), or a shape (-1, shape). Return (-1, -1) if we are stuck."""
    n, n_words = domain.shape
    fewest, cell, shape = 1 << 30, -1, -1
    for i in range(n):
        if not used[i]:
            size = 0
            for w in range(n_words):
                size += _popcount(domain[i, w])
            if size < fewest:
                fewest, cell = size, i
    if fewest == 0:
        return -1, -1
    for k in range(len(copies)):
        if copies[k]:
            size, n_cells = 0, 0
            for i in range(n):
                if not used[i]:
                    here = 0
                    for w in range(n_words):
                        here += _popcount(domain[i, w] & of_shape[k, w])
                    size += here
                    n_cells += here > 0
            if n_cells < copies[k]:
                return -1, -1
            if size < fewest:
                fewest, cell, shape = size, -1, k
    return cell, shape


@nb.njit(cache=True)
def _explore(domains, fits, of_shape, kind, sides_of, copies, max_solutions, max_placed, t):
    # domains[depth, i] is the set of candidates (oriented pieces) for the cell i, as a bit set.
    n, n_words, m = domains.shape[1], domains.shape[2], len(kind)
    used = np.zeros(n, np.bool_)
    solutions = placed = depth = 0
    cell, shape = np.zeros(n + 1, np.int64), np.zeros(n + 1, np.int64)
    cursor = np.zeros(n + 1, np.int64)  # next choice i * m + c, for the cell i and candidate c
    stop = np.zeros(n + 1, np.int64)
    entering = True
    while True:
        if entering:
            entering = False
            cursor[depth] = stop[depth] = 0
            if depth == n:
                solutions += 1
            else:
                i, k = _fewest_choices(domains[depth], of_shape, used, copies)
                cell[depth], shape[depth] = i, k
                if i >= 0:
                    cursor[depth], stop[depth] = i * m, (i + 1) * m
                elif k >= 0:
                    stop[depth] = n * m
        if solutions > max_solutions or placed > max_placed:
            break

        # Next choice at this depth.
        while cursor[depth] < stop[depth]:
            i, c = divmod(cursor[depth], m)
            if used[i]:
                cursor[depth] += m - c
            elif (domains[depth, i, c >> 6] >> np.uint64(c & 63)) & np.uint64(1) and (
                shape[depth] < 0 or kind[c] == shape[depth]
            ):
                break
            else:
                cursor[depth] += 1

        if cursor[depth] == stop[depth]:  # no more choice: take back the previous piece
            if depth == 0:
                break
            depth -= 1
            i, c = divmod(cursor[depth], m)
            used[i] = False
            copies[kind[c]] += 1
            cursor[depth] += 1
            continue

        i, c = divmod(cursor[depth], m)
        k = kind[c]
        placed += 1
        used[i] = True
        copies[k] -= 1
        new = domains[depth + 1]
        new[:] = domains[depth]
        for j in range(n):
            # Identical pieces: the copies are placed in increasing order of the cells.
            if not used[j] and (copies[k] == 0 or (shape[depth] >= 0 and j < i)):
                for w in range(n_words):
                    new[j, w] &= ~of_shape[k, w]
        for s in range(t.neighbor.shape[1]):
            j = t.neighbor[i, s]
            if j >= 0 and not used[j]:
                side = t.mate[sides_of[c, s]]
                for w in range(n_words):
                    new[j, w] &= fits[t.neighbor_side[i, s], side, w]
        depth += 1
        entering = True
    return solutions, placed


@nb.njit(cache=True)
def count_solutions(codes, max_solutions, max_placed, t):
    """Return (number of solutions, number of pieces placed). The search stops beyond the maxima."""
    n, n_sides = t.neighbor.shape
    shapes, copies = np.zeros(n, np.int64), np.zeros(n, np.int64)
    n_shapes = 0
    for i in range(n):
        k = 0
        while k < n_shapes and shapes[k] != t.shape[codes[i]]:
            k += 1
        shapes[k] = t.shape[codes[i]]
        copies[k] += 1
        n_shapes = max(n_shapes, k + 1)

    kind, candidates = np.zeros(2 * n_sides * n, np.int64), np.zeros(2 * n_sides * n, np.int64)
    m = 0
    for k in range(n_shapes):
        for code in t.orientations[shapes[k]]:
            if code >= 0:
                kind[m], candidates[m] = k, code
                m += 1
    kind, sides_of = kind[:m], np.zeros((m, n_sides), np.int64)
    n_words = (m + 63) // 64
    fits = np.zeros((n_sides, t.base, n_words), np.uint64)
    of_shape = np.zeros((n_shapes, n_words), np.uint64)
    for c in range(m):
        w, bit = c >> 6, np.uint64(1) << np.uint64(c & 63)
        of_shape[kind[c], w] |= bit
        for s in range(n_sides):
            sides_of[c, s] = t.digits[candidates[c], s]
            fits[s, sides_of[c, s], w] |= bit

    domains = np.zeros((n + 1, n, n_words), np.uint64)
    for i in range(n):
        for k in range(n_shapes):
            domains[0, i] |= of_shape[k]
        for s in range(n_sides):
            if t.neighbor[i, s] < 0:
                domains[0, i] &= fits[s, 0]
    copies = copies[:n_shapes]
    return _explore(domains, fits, of_shape, kind, sides_of, copies, max_solutions, max_placed, t)


@nb.njit(cache=True)
def unique_difficulty(sides, t):
    """The difficulty of a puzzle, or 0 if there are several solutions."""
    orbit = orbit_size(sides, t)
    solutions, placed = count_solutions(piece_codes(sides, t), orbit, 1 << 60, t)
    return placed / orbit if solutions == orbit else 0.0


class Result(NamedTuple):
    solutions: int  # number of ways to fill the board
    images: int  # number of images of the given solution under the symmetries of the board
    placed: int  # number of pieces placed by the solver


def solve(puzzle: Puzzle) -> Result:
    """Count all the solutions of a puzzle."""
    t = tables(puzzle.board, puzzle.shifted)
    sides = np.array(puzzle.sides)
    solutions, placed = count_solutions(piece_codes(sides, t), 1 << 60, 1 << 60, t)
    return Result(solutions, int(orbit_size(sides, t)), placed)


def is_unique(puzzle: Puzzle) -> bool:
    """Is there only one solution, up to the symmetries of the board?"""
    return difficulty(puzzle) > 0


def difficulty(puzzle: Puzzle) -> float:
    """The number of pieces placed by the solver, or 0 if there are several solutions."""
    return unique_difficulty(np.array(puzzle.sides), tables(puzzle.board, puzzle.shifted))
