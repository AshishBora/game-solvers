"""Record a video of Playwright solving a live puzzle-shingoki.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.record import record_puzzle_solve
from shingoki.python_constraint_shingoki import ShingokiPuzzle, SolverVersion, solve

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "shingoki_25x25_hard.mp4"


def record_solve(size_id=16, out_path=DEFAULT_OUT, click_delay_ms=10):
    """Open puzzle-shingoki.com/?size=<size_id>, solve it, and save a video."""
    url = f"https://www.puzzle-shingoki.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || 25,
                height: Game?.puzzleHeight || 25,
            })"""
        )
        puzzle = ShingokiPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")

        total_edges = len(sol["h"]) + len(sol["v"])
        print(f"Solved {puzzle.width}x{puzzle.height} in {solve_ms:.2f} ms ({total_edges} edges)")

        frame_rect = page.locator(".pz-s-board-frame").bounding_box()
        cw = frame_rect["width"] / puzzle.vw
        ch = frame_rect["height"] / puzzle.vh

        for r, c in sorted(sol["h"]):
            cx = frame_rect["x"] + (c + 1.0) * cw
            cy = frame_rect["y"] + (r + 0.5) * ch
            page.mouse.click(cx, cy)
            if click_delay_ms > 0:
                page.wait_for_timeout(click_delay_ms)

        for r, c in sorted(sol["v"]):
            cx = frame_rect["x"] + (c + 0.5) * cw
            cy = frame_rect["y"] + (r + 1.0) * ch
            page.mouse.click(cx, cy)
            if click_delay_ms > 0:
                page.wait_for_timeout(click_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Shingoki board.")
    parser.add_argument("--size", type=int, default=16, help="puzzle-shingoki.com size ID (16=25x25 Hard)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=10)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
