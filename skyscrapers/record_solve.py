"""Record a video of Playwright solving a live puzzle-skyscrapers.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from common.record import fill_pz_grid, record_puzzle_solve
from skyscrapers.python_constraint_skyscrapers import (
    SkyscrapersPuzzle,
    SolverVersion,
    solve,
)

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "skyscrapers_9x9_monthly.mp4"


def record_solve(size_id=11, out_path=DEFAULT_OUT, click_delay_ms=25):
    url = f"https://www.puzzle-skyscrapers.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || 9,
                height: Game?.puzzleHeight || 9,
            })"""
        )
        puzzle = SkyscrapersPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")
        moves = [
            (r, c, sol[get_cell_id(r, c)])
            for r in range(puzzle.n)
            for c in range(puzzle.n)
            if puzzle.locked[r][c] == 0
        ]
        print(f"Solved {puzzle.n}x{puzzle.n} in {solve_ms:.2f} ms ({len(moves)} cells)")
        # .pz-s-board-frame includes 1-cell border clues on all 4 sides -> (N + 2) x (N + 2)
        frame_rect = page.locator(".pz-s-board-frame").bounding_box()
        cw = frame_rect["width"] / (puzzle.n + 2)
        ch = frame_rect["height"] / (puzzle.n + 2)
        for r, c, val in moves:
            page.mouse.click(frame_rect["x"] + (c + 1.5) * cw, frame_rect["y"] + (r + 1.5) * ch)
            page.keyboard.press(str(val))
            if click_delay_ms > 0:
                page.wait_for_timeout(click_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Skyscrapers board.")
    parser.add_argument("--size", type=int, default=11, help="puzzle-skyscrapers.com size ID (11=9x9 Special Monthly)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=25)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
