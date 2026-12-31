import re
import xml.etree.ElementTree as ET

import numpy as np

from jigsaw.export import ALL, BASE, FRAME, write_dxf, write_svg
from jigsaw.shapes import border_path, cuts, frame_path, piece_path, polygon


def area(points):
    x, y = points.T
    return 0.5 * float(np.sum(x * np.roll(y, -1) - y * np.roll(x, -1)))


def test_pieces_fill_the_board(puzzle):
    board = puzzle.board
    pieces = [
        polygon(board.corners[i, 0], piece_path(board.corners[i], piece, puzzle.shifted))
        for i, piece in enumerate(puzzle.pieces)
    ]
    cell = area(board.corners[0])
    assert np.isclose(sum(map(area, pieces)), len(board) * cell)
    assert np.isclose(area(frame_path(board)), len(board) * cell)


def test_both_pieces_agree_on_their_cut(puzzle):
    board = puzzle.board
    for (i, s), (start, path) in zip(board.edges, cuts(puzzle), strict=True):
        j, back = board.neighbor[i, s], board.neighbor_side[i, s]
        corners = board.corners[j]
        outline = polygon(corners[0], piece_path(corners, puzzle.pieces[j], puzzle.shifted))
        assert back >= 0
        for point in polygon(start, path):
            assert np.min(np.linalg.norm(outline - point, axis=1)) < 1e-9


def test_tabs_are_half_disks(puzzle):
    # Hence, a piece can slide in the direction of its tab.
    for start, path in cuts(puzzle):
        arcs = [segment for segment in path if segment[0] == "arc"]
        for _, _, center, _, first, last in arcs:
            side = path[-1][1] - start
            assert np.isclose(abs(last - first), np.pi)
            assert np.isclose(np.cross([*side, 0], [*(center - start), 0])[2], 0)


def test_files(puzzle, tmp_path):
    n_tabs = sum(a > 0 for a in puzzle.sides)
    write_svg(puzzle, tmp_path / "cut.svg", side=30)
    root = ET.parse(tmp_path / "cut.svg").getroot()
    pieces = root.find("{*}g[@id='pieces']")
    assert len(pieces) == len(puzzle.board.edges)
    assert sum(path.get("d").count("A") for path in pieces) == n_tabs

    write_dxf(puzzle, tmp_path / "cut.dxf", side=30)
    text = (tmp_path / "cut.dxf").read_text()
    assert len(re.findall(r"^ARC$", text, re.MULTILINE)) == n_tabs
    assert text.endswith("EOF\n")


def test_parts(puzzle, tmp_path):
    sizes = set()
    for parts in (ALL, FRAME, BASE):
        write_svg(puzzle, tmp_path / "a.svg", parts=parts)
        write_dxf(puzzle, tmp_path / "a.dxf", parts=parts)
        root = ET.parse(tmp_path / "a.svg").getroot()
        assert tuple(group.get("id") for group in root) == parts
        sizes.add((root.get("width"), root.get("height")))
        layers = re.findall(r"^8\n(.*)$", (tmp_path / "a.dxf").read_text(), re.MULTILINE)
        assert set(layers) == {part.upper() for part in parts}
    assert len(sizes) == 1  # the frame and the base have the same size


def test_frame_is_wide_enough(puzzle):
    # The border is convex, and the outline is inside, at distance 0.4 from its sides.
    border = polygon(*border_path(puzzle.board, margin=0.4, radius=0.45))
    along = np.roll(border, -1, axis=0) - border
    keep = np.linalg.norm(along, axis=1) > 1e-9
    border, along = border[keep], along[keep]
    outward = np.column_stack([along[:, 1], -along[:, 0]])
    outward /= np.linalg.norm(outward, axis=1)[:, None]
    distances = np.sum((border[:, None] - frame_path(puzzle.board)) * outward[:, None], axis=2)
    assert distances.min() > 0.36
    assert area(border) > area(frame_path(puzzle.board))
