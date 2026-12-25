"""Record a video of Playwright solving a live puzzle-futoshiki.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from common.record import fill_pz_grid, record_puzzle_solve
from futoshiki.python_constraint_futoshiki import (
    FutoshikiPuzzle,
    SolverVersion,
    solve,
)

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "futoshiki_15x15_monthly.mp4"


def _val_to_key(val):
    if 1 <= val <= 9:
        return str(val)
    return chr(ord("a") + val - 10)


def record_solve(path="/monthly-futoshiki/", out_path=DEFAULT_OUT, click_delay_ms=15):
    url = f"https://www.puzzle-futoshiki.com{path}"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || 15,
                height: Game?.puzzleHeight || 15,
            })"""
        )
        puzzle = FutoshikiPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")
        moves = [
            (r, c, _val_to_key(sol[get_cell_id(r, c)]))
            for r in range(puzzle.n)
            for c in range(puzzle.n)
            if puzzle.givens[r][c] == 0
        ]
        print(f"Solved {puzzle.n}x{puzzle.n} in {solve_ms:.2f} ms ({len(moves)} cells)")
        fill_pz_grid(page, puzzle.n, moves, delay_ms=click_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Futoshiki board.")
    parser.add_argument(
        "--path",
        type=str,
        default="/monthly-futoshiki/",
        help="puzzle-futoshiki.com path (default: /monthly-futoshiki/ for 15x15 Special Monthly)",
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=15)
    args = parser.parse_args()
    record_solve(path=args.path, out_path=args.out, click_delay_ms=args.delay_ms)
