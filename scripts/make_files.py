"""Check the puzzles of data/puzzles.csv, and write their files in the folder puzzles/."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt

from jigsaw import BOARDS, Puzzle, solve
from jigsaw.drawing import draw_challenge, draw_solution
from jigsaw.export import ALL, BASE, FRAME, write_dxf, write_svg

ROOT = Path(__file__).parents[1]
SIDE = {4: 35.0, 6: 25.0}  # millimeters
COLUMNS = {5: 5, 7: 4, 8: 4, 9: 3, 10: 4, 12: 4, 15: 5}

PAGE = """# {title}

![The pieces, and the frame](pieces.png)

| Pieces | Different shapes | Tabs | Difficulty | Found by |
|---|---|---|---|---|
| {n_pieces} | {n_shapes} | {tabs} | {difficulty:.0f} | {found_by} |

{comment}

{outline}

**Files for the laser cutter.** The side of a cell is {side:.0f} mm.

- Pieces and frame (warning, this shows the solution): [cut.svg](cut.svg), [cut.dxf](cut.dxf)
- Frame only: [frame.svg](frame.svg), [frame.dxf](frame.dxf)
- Base, to be glued under the frame: [base.svg](base.svg), [base.dxf](base.dxf)

<details>
<summary>Solution (spoiler!)</summary>

![The solution](solution.png)

Two pieces with the same letter are equal.

</details>
"""


def save(draw, path, **options):
    figure, ax = plt.subplots(figsize=(9, 4))
    draw(ax, **options)
    figure.savefig(
        path, dpi=130, bbox_inches="tight", facecolor="white", metadata={"Software": None}
    )
    plt.close(figure)


def main():
    with (ROOT / "data" / "puzzles.csv").open() as file:
        rows = list(csv.DictReader(file))

    for row in rows:
        board = BOARDS[row["board"]]
        puzzle = Puzzle.from_string(board, row["sides"], row["tabs"] == "shifted")
        result = solve(puzzle)
        if result.solutions != result.images:
            raise ValueError(f"{row['folder']}: several solutions")
        difficulty = result.placed / result.images
        print(f"{row['folder']}: {len(puzzle.shapes)} shapes, difficulty {difficulty:.1f}")

        folder = ROOT / "puzzles" / row["folder"]
        folder.mkdir(parents=True, exist_ok=True)
        columns = COLUMNS[len(board)]
        save(
            lambda ax, p=puzzle, c=columns: draw_challenge(ax, p, columns=c), folder / "pieces.png"
        )
        save(lambda ax, p=puzzle: draw_solution(ax, p), folder / "solution.png")
        for name, parts in (("cut", ALL), ("frame", FRAME), ("base", BASE)):
            write_svg(puzzle, folder / f"{name}.svg", side=SIDE[board.n_sides], parts=parts)
            write_dxf(puzzle, folder / f"{name}.dxf", side=SIDE[board.n_sides], parts=parts)
        text = PAGE.format(
            title=f"{int(row['folder'][:2])}. {row['title']}",
            n_pieces=len(board),
            n_shapes=len(puzzle.shapes),
            tabs=row["tabs"],
            difficulty=difficulty,
            found_by=row["found_by"],
            comment=row["comment"],
            outline=row["goal"],
            side=SIDE[board.n_sides],
        )
        (folder / "README.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
