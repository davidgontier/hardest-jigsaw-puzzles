import random

import pytest

from jigsaw import BOARDS, Puzzle, difficulty, is_unique, solve
from jigsaw.puzzle import MATE, orientations


def all_solutions(puzzle):
    """Another solver, slow and simple: it fills the cells one after the other."""
    board, mate = puzzle.board, MATE[puzzle.shifted]
    copies = dict(puzzle.shapes)
    choices = {shape: orientations(shape, puzzle.shifted) for shape in copies}
    placed, found = [], set()

    def fill(i):
        if i == len(board):
            found.add(tuple(placed))
            return
        wanted = {}
        for s, j in enumerate(board.neighbor[i]):
            if j < 0:
                wanted[s] = 0
            elif j < i:
                wanted[s] = mate[placed[j][board.neighbor_side[i, s]]]
        for shape in copies:
            if copies[shape]:
                for piece in choices[shape]:
                    if all(piece[s] == a for s, a in wanted.items()):
                        copies[shape] -= 1
                        placed.append(piece)
                        fill(i + 1)
                        placed.pop()
                        copies[shape] += 1

    fill(0)
    return found


def test_collection_has_only_one_solution(puzzle):
    assert is_unique(puzzle)
    assert solve(puzzle).images == len(puzzle.images())
    if len(puzzle.board) <= 9:
        assert all_solutions(puzzle) == puzzle.images()


@pytest.mark.parametrize("name", ["3x3", "hexagons-5", "hexagons-7"])
@pytest.mark.parametrize("shifted", [False, True])
def test_random_puzzles(name, shifted):
    rng = random.Random(0)
    board = BOARDS[name]
    for _ in range(10):
        sides = tuple(rng.randrange(len(MATE[shifted])) for _ in board.edges)
        puzzle = Puzzle(board, sides, shifted)
        solutions, images, _ = solve(puzzle)
        assert solutions == len(all_solutions(puzzle))
        assert images == len(puzzle.images())
        assert is_unique(puzzle) == (solutions == images)


def test_old_3x4_puzzle_has_124_solutions():
    # The one which was cut in 2020.
    puzzle = Puzzle.from_string(BOARDS["3x4"], "22010012211021122", shifted=False)
    assert len(puzzle.shapes) == 12
    assert solve(puzzle)[:2] == (4 * 124, 4)
    assert difficulty(puzzle) == 0
