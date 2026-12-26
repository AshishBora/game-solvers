"""Record a video of Playwright solving a live puzzle-loop.com (Slitherlink) board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.record import record_puzzle_solve
from slitherlink.python_constraint_slitherlink import SlitherlinkPuzzle, SolverVersion, solve

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "slitherlink_40x50_monthly.mp4"


def record_solve(size_id=14, out_path=DEFAULT_OUT, click_delay_ms=0):
    url = f"https://www.puzzle-loop.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            "() => ({ task: typeof task !== 'undefined' ? task : null, width: Game?.puzzleWidth || 40, height: Game?.puzzleHeight || 50 })"
        )
        puzzle = SlitherlinkPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")
        edges = [("h", r, c) for r, c in sorted(sol["h"])] + [("v", r, c) for r, c in sorted(sol["v"])]
        print(f"Solved {puzzle.width}x{puzzle.height} in {solve_ms:.2f} ms ({len(edges)} edges)")
        frame_loc = page.locator(".pz-s-board-frame")
        pad = 11.0
        for i, (kind, r, c) in enumerate(edges):
            if i % 40 == 0:
                rect = frame_loc.bounding_box()
                cw = (rect["width"] - 2 * pad) / puzzle.width
                ch = (rect["height"] - 2 * pad) / puzzle.height
            if kind == "h":
                cx = rect["x"] + pad + (c + 0.5) * cw
                cy = rect["y"] + pad + r * ch
            else:
                cx = rect["x"] + pad + c * cw
                cy = rect["y"] + pad + (r + 0.5) * ch
            page.mouse.click(cx, cy)
            if click_delay_ms > 0:
                page.wait_for_timeout(click_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path, viewport=(1280, 1080))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Slitherlink board.")
    parser.add_argument("--size", type=int, default=14, help="14=40x50 Special Monthly")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=0)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
