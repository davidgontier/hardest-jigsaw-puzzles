"""List all the puzzles of the small boards, and write data/enumerations.csv.

The largest case (3x4) needs 3 GB of memory. The case of 7 hexagons is the longest one.
"""

import csv
from pathlib import Path

from jigsaw import BOARDS
from jigsaw.enumeration import enumerate_puzzles

CASES = (("3x3", False), ("3x4", False), ("hexagons-5", True), ("hexagons-7", True))
OUTPUT = Path(__file__).parents[1] / "data" / "enumerations.csv"


def main():
    with OUTPUT.open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            ["board", "tabs", "assemblies", "unique", "all_different", "hardest", "difficulty"]
        )
        for name, shifted in CASES:
            result = enumerate_puzzles(BOARDS[name], shifted)
            tabs = "shifted" if shifted else "centered"
            row = [name, tabs, *result[:3], result.hardest, f"{result.difficulty:.2f}"]
            print(*row, flush=True)
            writer.writerow(row)


if __name__ == "__main__":
    main()
