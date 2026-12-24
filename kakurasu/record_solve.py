"""Record a video of Playwright solving a live puzzle-kakurasu.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from common.record import record_puzzle_solve, set_cell_states
from kakurasu.python_constraint_kakurasu import KakurasuPuzzle, SolverVersion, solve

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "kakurasu_12x12_monthly.mp4"


def record_solve(size_id=14, out_path=DEFAULT_OUT, click_delay_ms=15):
    url = f"https://www.puzzle-kakurasu.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || 12,
                height: Game?.puzzleHeight || 12,
            })"""
        )
        puzzle = KakurasuPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")
        wants = {
            (r, c): 1
            for r in range(puzzle.height)
            for c in range(puzzle.width)
            if sol[get_cell_id(r, c)] == 1
        }
        print(f"Solved {puzzle.width}x{puzzle.height} in {solve_ms:.2f} ms ({len(wants)} shaded)")
        set_cell_states(page, puzzle.width, puzzle.height, wants, delay_ms=click_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Kakurasu board.")
    parser.add_argument("--size", type=int, default=14, help="puzzle-kakurasu.com size ID (14=12x12 Special Monthly)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=15)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
