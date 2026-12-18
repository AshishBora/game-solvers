"""Record a video of Playwright solving a live puzzle-minesweeper.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from common.record import fill_pz_grid, record_puzzle_solve
from minesweeper.python_constraint_minesweeper import (
    MinesweeperPuzzle,
    SolverVersion,
    solve,
)

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "minesweeper_20x20_hard.mp4"


def record_solve(slug="minesweeper-20x20-hard", out_path=DEFAULT_OUT, click_delay_ms=15):
    """Open puzzle-minesweeper.com/<slug>/, solve it, and save a video."""
    url = f"https://www.puzzle-minesweeper.com/{slug}/"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || 20,
                height: Game?.puzzleHeight || 20,
            })"""
        )
        puzzle = MinesweeperPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")

        moves = [
            (r, c)
            for r in range(puzzle.height)
            for c in range(puzzle.width)
            if puzzle.grid[r][c] == -1 and sol[get_cell_id(r, c)] == 1
        ]
        print(f"Solved {puzzle.width}x{puzzle.height} in {solve_ms:.2f} ms ({len(moves)} mines)")
        fill_pz_grid(page, puzzle.width, moves, delay_ms=click_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Minesweeper board.")
    parser.add_argument("--slug", type=str, default="minesweeper-20x20-hard")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=15)
    args = parser.parse_args()
    record_solve(slug=args.slug, out_path=args.out, click_delay_ms=args.delay_ms)
