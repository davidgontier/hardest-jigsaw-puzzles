"""Files for a laser cutter: SVG and DXF, in millimeters.

There are three groups of cuts, to be done in this order: the ``pieces``, the ``outline`` of the
board, and the outer ``border``, with rounded corners. Between the outline and the border, we get a
frame: glue it on a base (the border only) to get a tray.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from .puzzle import Puzzle
from .shapes import border_centers, border_path, cuts, frame_path

ALL = ("pieces", "outline", "border")
FRAME = ("outline", "border")
BASE = ("border",)
COLORS = {"pieces": "#0000ff", "outline": "#ff0000", "border": "#000000"}
PAGE_MARGIN = 2.0  # around the border in the SVG files, in millimeters


def _layout(puzzle: Puzzle, side: float, margin: float, radius: float):
    """The origin, and the size of the drawing, in millimeters."""
    centers = side * border_centers(puzzle.board, margin / side, radius / side)
    origin = centers.min(axis=0) - radius
    return origin, centers.max(axis=0) + radius - origin


def write_svg(
    puzzle: Puzzle,
    path,
    *,
    side: float = 30.0,
    margin: float = 10.0,
    radius: float = 12.0,
    parts=ALL,
) -> None:
    """Cut the blue lines first (the pieces), then the red ones (the outline), then the black ones
    (the border). ``margin`` is the width of the frame, and ``radius`` is the one of its corners."""
    origin, (width, height) = _layout(puzzle, side, margin, radius)

    def xy(point):
        return f"{point[0]:.3f} {height - point[1]:.3f}"  # the y axis goes down in SVG

    def data(start, segments):
        d = [f"M {xy(side * start - origin)}"]
        for segment in segments:
            end = xy(side * segment[1] - origin)
            if segment[0] == "line":
                d.append(f"L {end}")
            else:
                _, _, _, r, first, last = segment
                large, sweep = int(abs(last - first) > np.pi), int(last < first)
                d.append(f"A {side * r:.3f} {side * r:.3f} 0 {large} {sweep} {end}")
        return " ".join(d)

    outline = frame_path(puzzle.board)
    border = border_path(puzzle.board, margin / side, radius / side)
    paths = {
        "pieces": [data(*cut) for cut in cuts(puzzle)],
        "outline": [data(outline[0], [("line", point) for point in outline[1:]]) + " Z"],
        "border": [data(*border) + " Z"],
    }
    page = (width + 2 * PAGE_MARGIN, height + 2 * PAGE_MARGIN)
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{page[0]:.3f}mm" height="{page[1]:.3f}mm" '
        f'viewBox="{-PAGE_MARGIN} {-PAGE_MARGIN} {page[0]:.3f} {page[1]:.3f}" '
        'fill="none" stroke-width="0.1">',
    ]
    for part in parts:
        lines.append(f'  <g id="{part}" stroke="{COLORS[part]}">')
        lines += [f'    <path d="{d}"/>' for d in paths[part]]
        lines.append("  </g>")
    lines += ["</svg>", ""]
    Path(path).write_text("\n".join(lines), encoding="utf-8")


def write_dxf(
    puzzle: Puzzle,
    path,
    *,
    side: float = 30.0,
    margin: float = 10.0,
    radius: float = 12.0,
    parts=ALL,
) -> None:
    """DXF file (version R12), with one layer for each part: PIECES, OUTLINE and BORDER."""
    origin, (width, height) = _layout(puzzle, side, margin, radius)
    # $INSUNITS = 4: millimeters. The programs which only know R12 ignore it.
    codes = [(0, "SECTION"), (2, "HEADER"), (9, "$ACADVER"), (1, "AC1009")]
    codes += [(9, "$INSUNITS"), (70, 4), (0, "ENDSEC"), (0, "SECTION"), (2, "ENTITIES")]

    def line(a, b, layer):
        codes.extend([(0, "LINE"), (8, layer), (10, a[0]), (20, a[1]), (11, b[0]), (21, b[1])])

    for start, segments in cuts(puzzle) if "pieces" in parts else ():
        point = side * start - origin
        for segment in segments:
            end = side * segment[1] - origin
            if segment[0] == "line":
                line(point, end, "PIECES")
            else:
                _, _, center, r, first, last = segment
                c = side * center - origin
                # A DXF arc is always counterclockwise.
                low, high = np.degrees(sorted((first, last))) % 360
                codes += [(0, "ARC"), (8, "PIECES"), (10, c[0]), (20, c[1])]
                codes += [(40, side * r), (50, low), (51, high)]
            point = end

    def closed_polyline(vertices, layer):
        # A vertex is (point, bulge): the next segment is an arc of angle 4 * arctan(bulge).
        codes.extend([(0, "POLYLINE"), (8, layer), (66, 1), (70, 1)])
        for point, bulge in vertices:
            x, y = side * point - origin
            codes.extend([(0, "VERTEX"), (8, layer), (10, x), (20, y), (42, bulge)])
        codes.extend([(0, "SEQEND"), (8, layer)])

    if "outline" in parts:
        closed_polyline([(point, 0.0) for point in frame_path(puzzle.board)], "OUTLINE")
    if "border" in parts:
        _, segments = border_path(puzzle.board, margin / side, radius / side)
        vertices = []
        for (_, start), (_, end, _, _, first, last) in zip(
            segments[::2], segments[1::2], strict=True
        ):
            vertices += [(start, float(np.tan((last - first) / 4))), (end, 0.0)]
        closed_polyline(vertices, "BORDER")
    codes += [(0, "ENDSEC"), (0, "EOF")]
    text = "".join(
        f"{code}\n{value:.4f}\n" if isinstance(value, float) else f"{code}\n{value}\n"
        for code, value in codes
    )
    Path(path).write_text(text, encoding="ascii")
