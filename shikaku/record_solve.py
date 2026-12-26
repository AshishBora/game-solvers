"""Record a video of Playwright solving a live puzzle-shikaku.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.record import record_puzzle_solve
from shikaku.python_constraint_shikaku import ShikakuPuzzle, SolverVersion, solve

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "shikaku_40x50_monthly.mp4"


def record_solve(size_id=8, out_path=DEFAULT_OUT, drag_delay_ms=5):
    url = f"https://www.puzzle-shikaku.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            "() => ({ task: typeof task !== 'undefined' ? task : null, width: Game?.puzzleWidth || 40, height: Game?.puzzleHeight || 50 })"
        )
        puzzle = ShikakuPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")
        print(f"Solved {puzzle.width}x{puzzle.height} in {solve_ms:.2f} ms ({len(sol)} rectangles)")
        frame_loc = page.locator(".pz-s-board-frame")
        for i, (r1, c1, r2, c2) in enumerate(sol):
            if i % 20 == 0:
                rect = frame_loc.bounding_box()
                cw, ch = rect["width"] / puzzle.width, rect["height"] / puzzle.height
            x1 = rect["x"] + (c1 + 0.5) * cw
            y1 = rect["y"] + (r1 + 0.5) * ch
            x2 = rect["x"] + (c2 + 0.5) * cw
            y2 = rect["y"] + (r2 + 0.5) * ch
            page.mouse.move(x1, y1)
            page.mouse.down()
            page.mouse.move(x2, y2, steps=2)
            page.mouse.up()
            if drag_delay_ms > 0:
                page.wait_for_timeout(drag_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path, viewport=(1280, 1080))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Shikaku board.")
    parser.add_argument("--size", type=int, default=8, help="8=40x50 Special Monthly")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=5)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, drag_delay_ms=args.delay_ms)
