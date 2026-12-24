"""Record a video of Playwright solving a live puzzle-aquarium.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from aquarium.python_constraint_aquarium import AquariumPuzzle, SolverVersion, solve
from common.grid import get_cell_id
from common.record import record_puzzle_solve, set_cell_states

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "aquarium_30x30_monthly.mp4"


def record_solve(size_id=11, out_path=DEFAULT_OUT, click_delay_ms=5):
    url = f"https://www.puzzle-aquarium.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || 30,
                height: Game?.puzzleHeight || 30,
            })"""
        )
        puzzle = AquariumPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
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
        print(f"Solved {puzzle.width}x{puzzle.height} in {solve_ms:.2f} ms ({len(wants)} water cells)")
        set_cell_states(page, puzzle.width, puzzle.height, wants, delay_ms=click_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving an Aquarium board.")
    parser.add_argument("--size", type=int, default=11, help="puzzle-aquarium.com size ID (11=30x30 Special Monthly)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=5)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
