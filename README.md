# Hardest jigsaw puzzles

[![tests](https://github.com/davidgontier/hardest-jigsaw-puzzles/actions/workflows/tests.yml/badge.svg)](https://github.com/davidgontier/hardest-jigsaw-puzzles/actions/workflows/tests.yml)
[![Code: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)
[![Designs: CC BY-NC 4.0](https://img.shields.io/badge/designs-CC%20BY--NC%204.0-lightgrey.svg)](LICENSE-DESIGNS.md)

**What is the most difficult jigsaw puzzle... with only a few pieces?**

This repository contains some of these puzzles, ready for a laser cutter, and a program to find new ones.

![Seven pieces, and a frame](puzzles/03-seven-hexagons/pieces.png)

*Put these seven pieces in the frame. You can turn them, and flip them. Good luck!*

I designed the first puzzle (Square 3x3), and wrote the initial code, between 2019 and 2024. The code was entirely rewritten by Claude Opus 5.6 in 2026, and it found the other puzzles.

## The puzzles

There is no picture on the pieces, and **you can flip them**. Each puzzle has only one solution (we do not count the rotations and the reflections of the full puzzle).

| | Puzzle | Pieces | Different shapes | Tabs | Difficulty |
|---|---|---|---|---|---|
| <img src="puzzles/01-square/pieces.png" width="230"> | [1. Square](puzzles/01-square/) | 9 | 9 | centered | **41** |
| <img src="puzzles/02-five-hexagons/pieces.png" width="230"> | [2. Five hexagons](puzzles/02-five-hexagons/) | 5 | 4 | shifted | **33** |
| <img src="puzzles/03-seven-hexagons/pieces.png" width="230"> | [3. Seven hexagons](puzzles/03-seven-hexagons/) | 7 | 5 | shifted | **337** |
| <img src="puzzles/04-eight-hexagons/pieces.png" width="230"> | [4. Eight hexagons](puzzles/04-eight-hexagons/) | 8 | 8 | shifted | **623** |
| <img src="puzzles/05-nine-hexagons/pieces.png" width="230"> | [5. Nine hexagons](puzzles/05-nine-hexagons/) | 9 | 9 | shifted | **955** |
| <img src="puzzles/06-pyramid/pieces.png" width="230"> | [6. Pyramid](puzzles/06-pyramid/) | 10 | 10 | shifted | **1 061** |
| <img src="puzzles/07-rectangle/pieces.png" width="230"> | [7. Rectangle](puzzles/07-rectangle/) | 12 | 12 | shifted | **7 156** |
| <img src="puzzles/08-monster/pieces.png" width="230"> | [8. Monster](puzzles/08-monster/) | 15 | 15 | shifted | **93 021** |

The **difficulty** is the number of pieces that a careful computer has to place, before it is sure to have the only solution. The tabs are **centered**, or **shifted** to the left or to the right.

Click on a name to see the pieces, the files, and the solution (it is hidden, no spoiler).

**Where to start?** The intial square is already a good challenge (around 10 minutes to solve). Let me know how long you took to solve one of them.

## Cut a puzzle

Each folder contains three drawings, as SVG and DXF files, in millimeters:

- `cut`: the pieces, with a frame around them. Cut the blue lines first (the pieces), then the red ones (the outline), then the black ones (the outer border);
- `frame`: the frame only, if you want another color or another material;
- `base`: the outer border only. Glue the frame on it, and you get a tray for your puzzle.

<img src="figures/photo.jpg" width="450">

*The puzzle 1, in transparent acrylic. So close... but this is not the solution.*

You can choose the size:

```python
from jigsaw import BOARDS, Puzzle
from jigsaw.export import write_svg

puzzle = Puzzle.from_string(BOARDS["hexagons-7"], "04203231000", shifted=True)
write_svg(puzzle, "puzzle.svg", side=30, margin=15)  # the frame is 15 mm wide
```

**The pieces must be the same on both faces**: do not paint only one of them, it is a big hint.

## Find your own puzzle

You need Python 3.10 or later.

```bash
git clone https://github.com/davidgontier/hardest-jigsaw-puzzles.git
cd hardest-jigsaw-puzzles
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

A puzzle is given by a board, and by one digit per inner edge.

```python
from jigsaw import BOARDS, Puzzle, difficulty, solve

puzzle = Puzzle.from_string(BOARDS["hexagons-7"], "04203231000", shifted=True)
solve(puzzle)  # Result(solutions=2, images=2, placed=674)
difficulty(puzzle)  # 337.0
```

Here, there are two solutions, which are images of each other by a symmetry of the board.

```bash
python scripts/find_puzzles.py hexagons-8 --seeds 0 40 --processes 4
python scripts/enumerate_boards.py
python scripts/make_files.py
```

| File | Content |
|---|---|
| `src/jigsaw/board.py` | the boards, and their symmetries |
| `src/jigsaw/puzzle.py` | puzzles and pieces |
| `src/jigsaw/solver.py` | number of solutions, and difficulty |
| `src/jigsaw/enumeration.py` | all the puzzles of a small board |
| `src/jigsaw/search.py` | search of difficult puzzles |
| `src/jigsaw/shapes.py`, `export.py`, `drawing.py` | SVG and DXF files, pictures |
| `data/puzzles.csv` | the puzzles of this page |
| `data/enumerations.csv` | the results of the full enumerations |

## How does it work?

**The pieces.** Each side of a piece is flat, or has a tab, or has a hole. With only nine square pieces, this is not enough to make a very difficult puzzle. There are two ways to do better.

- **Use hexagons.** There are more ways to rotate a piece, and more edges inside the board.
- **Shift the tabs.** If a tab is on the left of its side, then it is on the right when we flip the piece. So the two faces of a piece are really different, and there are twice as many ways to place it.

**One solution.** Consider a board with $E$ inner edges, and tabs in the middle of the sides. There are $3^E$ ways to choose these edges, or $5^E$ with shifted tabs. For each of them, we look at the set of pieces. A puzzle has only one solution if and only if we never see the same set again (except for the images of the solution by the symmetries of the board). For a small board, we simply try everything.

| Board | Tabs | Boards to try | Puzzles with one solution | With different pieces only | Hardest |
|---|---|---|---|---|---|
| Square 3 x 3 | centered | 531 441 | 3 364 | 18 | 70 |
| Rectangle 3 x 4 | centered | 129 140 163 | 47 657 | 6 | 1 275 |
| Five hexagons | shifted | 78 125 | 27 905 | 21 736 | 33 |
| Seven hexagons | shifted | 48 828 125 | 16 658 073 | 12 193 106 | 337 |

The last column is the difficulty of the hardest puzzle, when identical pieces are allowed (we define the difficulty below).



**The difficulty.** The solver counts the number of choices for each empty place, and for each remaining piece. It always plays where there are the fewest choices, as a careful human would do, and it explores everything. The **difficulty** is the number of pieces that it places, divided by the number of images of the solution. It depends a little on the way we number the cells, when there is a tie.

**Search.** For larger boards, there are too many puzzles. We use simulated annealing: we change some edges at random, and we keep the new puzzle if it still has one solution, and if it is more difficult (or not much easier). We also ask that the tabs link all the pieces.

**Is it really the hardest?** For the five and the seven hexagons, yes: we tried everything, and no puzzle has a larger difficulty. For the other ones, this is only the best puzzle that we found. And a computer is not a human! The only true test is to cut the puzzle, and to give it to a friend.

## Inspiration

I started this project after solving the beautiful *Nosey Puzzle*, by Alexander E. Holroyd, and the difficult *Jigsaw Puzzle 29*, by Yuu Asaka.

## License

The code is under the [MIT license](LICENSE). The puzzles are under the license [CC BY-NC 4.0](LICENSE-DESIGNS.md): you can cut and share them, but do not sell them without permission.
