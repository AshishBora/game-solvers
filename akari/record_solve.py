"""Record a video of Playwright solving a live puzzle-light-up.com Akari board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from akari.python_constraint_akari import AkariPuzzle, SolverVersion, solve
from akari.scrape_puzzles import decode_task
from common.grid import get_cell_id
from common.record import fill_pz_grid, record_puzzle_solve

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "akari_25x25_hard.mp4"


def record_solve(size_id=11, out_path=DEFAULT_OUT, click_delay_ms=15):
    """Open puzzle-light-up.com/?size=<size_id>, solve it, and save a video."""
    url = f"https://www.puzzle-light-up.com/?size={size_id}"

    def _play(page):
        task = page.evaluate("() => typeof task !== 'undefined' ? task : null")
        if not task:
            raise RuntimeError("Could not read task from page")
        grid = decode_task(task)
        puzzle = AkariPuzzle(grid)

        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V5)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")

        bulbs = [
            (i, j)
            for i in range(puzzle.n)
            for j in range(puzzle.n)
            if grid[i][j] == 6 and sol[get_cell_id(i, j)] == 1
        ]
        print(f"Solved {puzzle.n}x{puzzle.n} in {solve_ms:.2f} ms ({len(bulbs)} bulbs)")
        fill_pz_grid(page, puzzle.n, bulbs, delay_ms=click_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving an Akari board.")
    parser.add_argument("--size", type=int, default=11, help="puzzle-light-up.com size ID (11=25x25 Hard)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=15, help="Delay between clicks in ms")
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)