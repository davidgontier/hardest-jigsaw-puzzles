import numpy as np
import pytest

from jigsaw import BOARDS

N_SYMMETRIES = {
    "3x3": 8,
    "3x4": 4,
    "3x5": 4,
    "hexagons-5": 2,
    "hexagons-7": 2,
    "hexagons-8": 2,
    "hexagons-9": 4,
    "hexagons-10": 6,
}


@pytest.mark.parametrize("name", BOARDS)
def test_symmetries(name):
    board = BOARDS[name]
    assert len(board.symmetries) == N_SYMMETRIES[name]
    for cells, sides, _ in board.symmetries:
        assert sorted(cells) == list(range(len(board)))
        for i, s in board.edges:
            j, back = board.neighbor[i, s], board.neighbor_side[i, s]
            assert board.neighbor[cells[i], sides[i, s]] == cells[j]
            assert board.neighbor_side[cells[i], sides[i, s]] == sides[j, back]


@pytest.mark.parametrize("name", BOARDS)
def test_two_neighbors_share_the_corners_of_their_edge(name):
    board = BOARDS[name]
    n = board.n_sides
    for i, s in board.edges:
        j, back = board.neighbor[i, s], board.neighbor_side[i, s]
        assert np.allclose(board.corners[i, s], board.corners[j, (back + 1) % n])
        assert np.allclose(board.corners[i, (s + 1) % n], board.corners[j, back])
