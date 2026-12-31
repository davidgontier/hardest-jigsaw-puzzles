"""Drawing of the sides: a tab is a half-disk, so the pieces slide in and out.

The lengths are relative to the side of a cell. Each path is a list of segments: ``("line", end)``
or ``("arc", end, center, radius, start angle, end angle)``, in radians. The arcs of a tab are
clockwise or counterclockwise depending on the sign of ``end angle - start angle``.
"""

from __future__ import annotations

import numpy as np

from .board import Board
from .puzzle import Puzzle

RADIUS = {False: 0.2, True: 0.15}  # of the half-disks: centered and shifted tabs
SHIFT = 0.2  # from the middle of the side, for the shifted tabs


def _sign_and_shift(side: int, shifted: bool) -> tuple[int, float]:
    if side == 0:
        return 0, 0.0
    if not shifted:
        return (1, 0.0) if side == 1 else (-1, 0.0)
    # The cells are drawn counterclockwise: the left of a side is its end.
    return (1 if side <= 2 else -1), (SHIFT if side % 2 else -SHIFT)


def side_path(start, end, side: int, shifted: bool) -> list[tuple]:
    """The path of a side, when we go around the piece counterclockwise."""
    start, end = np.asarray(start, dtype=float), np.asarray(end, dtype=float)
    sign, shift = _sign_and_shift(side, shifted)
    if sign == 0:
        return [("line", end)]
    length = np.linalg.norm(end - start)
    along = (end - start) / length
    outward = np.array([along[1], -along[0]])
    radius = RADIUS[shifted] * length
    center = (start + end) / 2 + shift * length * along
    direction = np.arctan2(outward[1], outward[0]) + (0 if sign > 0 else np.pi)
    angles = (direction - sign * np.pi / 2, direction + sign * np.pi / 2)
    return [
        ("line", center - radius * along),
        ("arc", center + radius * along, center, radius, *angles),
        ("line", end),
    ]


def piece_path(corners, piece, shifted: bool) -> list[tuple]:
    """The closed path of a piece. It starts at the first corner."""
    n = len(piece)
    return [
        segment
        for s in range(n)
        for segment in side_path(corners[s], corners[(s + 1) % n], piece[s], shifted)
    ]


def frame_path(board: Board) -> np.ndarray:
    """The corners of the boundary of the board, counterclockwise."""
    following = {}
    for i in range(len(board)):
        for s in range(board.n_sides):
            if board.neighbor[i, s] < 0:
                a, b = board.corners[i, s], board.corners[i, (s + 1) % board.n_sides]
                following[tuple(np.round(a, 6))] = (tuple(np.round(b, 6)), a)
    start = key = next(iter(following))
    points = []
    while True:
        key, point = following[key]
        points.append(point)
        if key == start:
            return np.array(points)


def _convex_hull(points: np.ndarray) -> np.ndarray:
    """The corners of the convex hull, counterclockwise."""

    def half(sequence):
        chain = []
        for p in sequence:
            while len(chain) > 1:
                (ax, ay), (bx, by) = chain[-1] - chain[-2], p - chain[-1]
                if ax * by - ay * bx > 1e-9:
                    break
                chain.pop()
            chain.append(p)
        return chain[:-1]

    points = points[np.lexsort(np.round(points, 6).T[::-1])]
    return np.array(half(points) + half(points[::-1]))


def border_centers(board: Board, margin: float, radius: float) -> np.ndarray:
    """The outer border of the frame is a polygon with rounded corners. It has the shape of the
    board: a rectangle, a triangle, a trapezoid or a lozenge.

    We return the centers of its corners, which are arcs of the given radius."""
    hull = _convex_hull(board.centers)
    along = np.roll(hull, -1, axis=0) - hull
    along /= np.linalg.norm(along, axis=1)[:, None]
    normals = np.column_stack([along[:, 1], -along[:, 0]])
    # The side k is on the line x . normals[k] = distances[k].
    distances = (frame_path(board) @ normals.T).max(axis=0) + margin - radius
    return np.array(
        [np.linalg.solve(normals[[k - 1, k]], distances[[k - 1, k]]) for k in range(len(normals))]
    )


def border_path(board: Board, margin: float, radius: float) -> tuple[np.ndarray, list[tuple]]:
    """The outer border, as (starting point, closed path), counterclockwise."""
    centers = border_centers(board, margin, radius)
    along = np.roll(centers, -1, axis=0) - centers
    angles = np.arctan2(along[:, 1], along[:, 0]) - np.pi / 2  # outward normals of the sides

    def point(k, angle):
        return centers[k] + radius * np.array([np.cos(angle), np.sin(angle)])

    path = []
    for k in range(len(centers)):
        turn = (angles[k] - angles[k - 1]) % (2 * np.pi)
        first, last = angles[k - 1], angles[k - 1] + turn
        path += [
            ("line", point(k, first)),
            ("arc", point(k, last), centers[k], radius, first, last),
        ]
    return path[-1][1], path


def cuts(puzzle: Puzzle) -> list[tuple[np.ndarray, list[tuple]]]:
    """The inner cuts, as (starting point, path). Each edge is cut only once."""
    corners = puzzle.board.corners
    return [
        (
            corners[i, s],
            side_path(corners[i, s], corners[i, (s + 1) % len(corners[i])], a, puzzle.shifted),
        )
        for (i, s), a in zip(puzzle.board.edges, puzzle.sides, strict=True)
    ]


def polygon(start, path, n_points: int = 40) -> np.ndarray:
    """The points of a path, with the arcs replaced by broken lines."""
    points = [np.asarray(start)[None]]
    for segment in path:
        if segment[0] == "arc":
            _, _, center, radius, first, last = segment
            angles = np.linspace(first, last, n_points)
            points.append(center + radius * np.column_stack([np.cos(angles), np.sin(angles)]))
        else:
            points.append(np.asarray(segment[1])[None])
    return np.concatenate(points)
