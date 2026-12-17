"""Record a video of Playwright solving a live puzzle-pipes.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from common.record import fill_pz_grid, record_puzzle_solve
from pipes.python_constraint_pipes import PipesPuzzle, SolverVersion, solve

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "pipes_25x25.mp4"


def record_solve(size_id=6, out_path=DEFAULT_OUT, click_delay_ms=5):
    """Open puzzle-pipes.com/?size=<size_id>, solve it, and save a video."""
    url = f"https://www.puzzle-pipes.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || 25,
                height: Game?.puzzleHeight || 25,
            })"""
        )
        puzzle = PipesPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")

        moves = []
        for r in range(puzzle.height):
            for c in range(puzzle.width):
                rot_k = sol[get_cell_id(r, c)]
                clicks = (4 - rot_k) % 4
                for _ in range(clicks):
                    moves.append((r, c))

        print(f"Solved {puzzle.width}x{puzzle.height} in {solve_ms:.2f} ms ({len(moves)} clicks)")
        fill_pz_grid(page, puzzle.width, moves, delay_ms=click_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Pipes board.")
    parser.add_argument("--size", type=int, default=6, help="puzzle-pipes.com size ID (6=25x25)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=5)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
