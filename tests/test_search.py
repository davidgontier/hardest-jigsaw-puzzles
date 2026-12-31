from pathlib import Path

import pytest
from conftest import rows

from jigsaw import BOARDS, difficulty
from jigsaw.enumeration import enumerate_puzzles
from jigsaw.search import anneal, search


@pytest.mark.parametrize("name, shifted", [("3x3", False), ("hexagons-5", True)])
def test_enumeration(name, shifted):
    result = enumerate_puzzles(BOARDS[name], shifted)
    row = next(row for row in rows("enumerations.csv") if row["board"] == name)
    assert [int(row[key]) for key in ("assemblies", "unique", "all_different")] == list(result[:3])
    assert (
        difficulty(result.hardest) == result.difficulty == pytest.approx(float(row["difficulty"]))
    )


def test_annealing_finds_the_hardest_puzzle_of_a_small_board():
    *_, (puzzle, value) = search(BOARDS["hexagons-5"], True, range(10))
    assert value == difficulty(puzzle) == 33


def test_annealing_is_reproducible():
    first, second = (anneal(BOARDS["3x3"], True, 1, max_stall=100, min_shapes=9) for _ in "ab")
    assert first == second
    assert len(first[0].shapes) == 9
    assert first[0].is_connected()


def test_files_are_there():
    folder = Path(__file__).parents[1] / "puzzles"
    for row in rows("puzzles.csv"):
        names = {path.name for path in (folder / row["folder"]).iterdir()}
        cuts = {f"{part}.{kind}" for part in ("cut", "frame", "base") for kind in ("svg", "dxf")}
        assert {"README.md", "pieces.png", "solution.png"} | cuts <= names
