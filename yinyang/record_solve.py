"""Record a video of Playwright solving a live puzzle-yin-yang.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from common.record import fill_pz_grid, record_puzzle_solve
from yinyang.python_constraint_yinyang import SolverVersion, YinYangPuzzle, solve

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "yinyang_20x20_hard.mp4"


def record_solve(size_id=11, out_path=DEFAULT_OUT, click_delay_ms=10):
    """Open puzzle-yin-yang.com/?size=<size_id>, solve it, and save a video."""
    url = f"https://www.puzzle-yin-yang.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || 20,
                height: Game?.puzzleHeight || 20,
            })"""
        )
        puzzle = YinYangPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")

        moves = []
        for r in range(puzzle.height):
            for c in range(puzzle.width):
                if puzzle.grid[r][c] in (0, 1):
                    continue
                val = sol[get_cell_id(r, c)]
                moves.append((r, c))
                if val == 0:
                    moves.append((r, c))

        print(f"Solved {puzzle.width}x{puzzle.height} in {solve_ms:.2f} ms ({len(moves)} clicks)")
        fill_pz_grid(page, puzzle.width, moves, delay_ms=click_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Yin-Yang board.")
    parser.add_argument("--size", type=int, default=11, help="puzzle-yin-yang.com size ID (11=20x20 Hard)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=10)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
