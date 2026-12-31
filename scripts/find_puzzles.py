"""Search difficult puzzles on a board. Example:

python scripts/find_puzzles.py hexagons-8 --seeds 0 40 --processes 4
"""

import argparse
import itertools
from concurrent.futures import ProcessPoolExecutor

from jigsaw import BOARDS
from jigsaw.search import anneal


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("board", choices=BOARDS)
    parser.add_argument("--centered", action="store_true", help="tabs in the middle of the sides")
    parser.add_argument("--seeds", type=int, nargs=2, default=(0, 20), metavar=("FIRST", "END"))
    parser.add_argument("--min-shapes", type=int, default=1, help="number of different shapes")
    parser.add_argument("--max-stall", type=int, default=1500, help="moves without progress")
    parser.add_argument("--processes", type=int, default=1)
    args = parser.parse_args()

    record = 0.0
    with ProcessPoolExecutor(args.processes) as pool:
        futures = [
            pool.submit(
                anneal,
                BOARDS[args.board],
                not args.centered,
                seed,
                max_stall=args.max_stall,
                min_shapes=args.min_shapes,
            )
            for seed in range(*args.seeds)
        ]
        for seed, future in zip(itertools.count(args.seeds[0]), futures, strict=False):
            puzzle, value = future.result()
            if value > record:
                record = value
                n_shapes = len(puzzle.shapes)
                print(
                    f"seed {seed}: {puzzle}  {n_shapes} shapes, difficulty {value:.1f}",
                    flush=True,
                )


if __name__ == "__main__":
    main()
