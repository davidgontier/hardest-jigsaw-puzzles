import pytest

from jigsaw import BOARDS, Puzzle
from jigsaw.puzzle import FLIP, MATE, orientations


@pytest.mark.parametrize("shifted", [False, True])
def test_mate_and_flip(shifted):
    for a in range(len(MATE[shifted])):
        assert MATE[shifted][MATE[shifted][a]] == a
        assert FLIP[shifted][FLIP[shifted][a]] == a
        assert MATE[shifted][FLIP[shifted][a]] == FLIP[shifted][MATE[shifted][a]]


def test_orientations():
    assert len(orientations((0, 0, 0, 0), False)) == 1
    assert len(orientations((1, 0, 0, 0), False)) == 4
    assert len(orientations((1, 2, 0, 0), False)) == 8
    assert len(orientations((1, 0, 0, 0), True)) == 8  # a shifted tab: the two faces differ


def test_string():
    puzzle = Puzzle.from_string(BOARDS["3x3"], "110201110021", shifted=False)
    assert str(puzzle) == "110201110021"
    with pytest.raises(ValueError):
        Puzzle.from_string(BOARDS["3x3"], "11020111002", shifted=False)
    with pytest.raises(ValueError):
        Puzzle.from_string(BOARDS["3x3"], "110201110023", shifted=False)


def test_collection_is_connected(puzzle):
    # The plain square of David's puzzle is linked to nothing.
    assert puzzle.is_connected() == (str(puzzle) != "110201110021")
