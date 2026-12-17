"""Record a video of Playwright solving a live puzzle-lollipops.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from common.record import fill_pz_grid, record_puzzle_solve
from lollipops.python_constraint_lollipops import (
    LollipopsPuzzle,
    SolverVersion,
    solve,
)

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "lollipops_25x25_hard.mp4"


def record_solve(size_id=9, out_path=DEFAULT_OUT, click_delay_ms=10):
    """Open puzzle-lollipops.com/?size=<size_id>, solve it, and save a video."""
    url = f"https://www.puzzle-lollipops.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || 25,
                height: Game?.puzzleHeight || 25,
            })"""
        )
        puzzle = LollipopsPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")

        moves = []
        for r in range(puzzle.height):
            for c in range(puzzle.width):
                if puzzle.grid[r][c] > 0:
                    continue
                val = sol[get_cell_id(r, c)]
                if val > 0:
                    for _ in range(val):
                        moves.append((r, c))

        print(f"Solved {puzzle.width}x{puzzle.height} in {solve_ms:.2f} ms ({len(moves)} clicks)")
        fill_pz_grid(page, puzzle.width, moves, delay_ms=click_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Lollipops board.")
    parser.add_argument("--size", type=int, default=9, help="puzzle-lollipops.com size ID (9=25x25 Hard)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=10)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
