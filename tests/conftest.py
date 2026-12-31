import csv
from pathlib import Path

from jigsaw import BOARDS, Puzzle

DATA = Path(__file__).parents[1] / "data"


def rows(name):
    with (DATA / name).open() as file:
        return list(csv.DictReader(file))


def load(row):
    return Puzzle.from_string(BOARDS[row["board"]], row["sides"], row["tabs"] == "shifted")


COLLECTION = {row["folder"]: load(row) for row in rows("puzzles.csv")}


def pytest_generate_tests(metafunc):
    if "puzzle" in metafunc.fixturenames:
        metafunc.parametrize("puzzle", COLLECTION.values(), ids=COLLECTION)
