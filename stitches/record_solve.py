"""Record a video of Playwright solving a live puzzle-stitches.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.record import record_puzzle_solve
from stitches.python_constraint_stitches import SolverVersion, StitchesPuzzle, solve

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "stitches_15x15_3_hard.mp4"


def record_solve(size_id=15, out_path=DEFAULT_OUT, click_delay_ms=15):
    """Open puzzle-stitches.com/?size=<size_id>, solve it, and save a video."""
    url = f"https://www.puzzle-stitches.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || 15,
                height: Game?.puzzleHeight || 15,
            })"""
        )
        import re as _re
        s_match = _re.search(r"stitches:\s*(\d+)", page.content())
        stitches_per_pair = int(s_match.group(1)) if s_match else 3
        puzzle = StitchesPuzzle.from_task(
            meta["task"],
            width=meta["width"],
            height=meta["height"],
            stitches_per_pair=stitches_per_pair,
        )
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")

        total = len(sol["h"]) + len(sol["v"])
        print(f"Solved {puzzle.width}x{puzzle.height} ({puzzle.stitches_per_pair}÷) in {solve_ms:.2f} ms ({total} stitches)")

        frame_rect = page.locator(".pz-s-board-frame").bounding_box()
        cw = frame_rect["width"] / puzzle.width
        ch = frame_rect["height"] / puzzle.height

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
    parser = argparse.ArgumentParser(description="Record Playwright solving a Stitches board.")
    parser.add_argument("--size", type=int, default=15, help="puzzle-stitches.com size ID (15=15x15/3÷ Hard)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=15)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
