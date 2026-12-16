"""Record a video of Playwright solving a live puzzle-nonograms.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from common.record import record_puzzle_solve
from nonograms.python_constraint_nonograms import NonogramPuzzle, SolverVersion, solve

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "nonogram_15x15.mp4"


def record_solve(size_id=2, out_path=DEFAULT_OUT, click_delay_ms=20):
    """Open puzzle-nonograms.com/?size=<size_id>, solve it, and save a video."""
    url = f"https://www.puzzle-nonograms.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || document.querySelectorAll('.nonograms-cell-back .row:first-child .cell').length,
                height: Game?.puzzleHeight || document.querySelectorAll('.nonograms-cell-back .row').length,
            })"""
        )
        puzzle = NonogramPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V2)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")

        cells = [
            (i, j)
            for i in range(puzzle.height)
            for j in range(puzzle.width)
            if sol[get_cell_id(i, j)] == 1
        ]
        print(f"Solved {puzzle.width}x{puzzle.height} in {solve_ms:.2f} ms ({len(cells)} cells)")

        rows = page.locator(".nonograms-cell-back .row")
        for r, c in cells:
            rows.nth(r).locator(".cell").nth(c).click()
            if click_delay_ms > 0:
                page.wait_for_timeout(click_delay_ms)

    record_puzzle_solve(url, ".nonograms-cell-back .row", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Nonogram.")
    parser.add_argument("--size", type=int, default=2, help="puzzle-nonograms.com size ID (2=15x15)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=20, help="Delay between cell clicks in ms")
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)