"""Record a video of Playwright solving a live puzzle-dominosa.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.record import record_puzzle_solve
from dominosa.python_constraint_dominosa import DominosaPuzzle, SolverVersion, solve

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "dominosa_40x40_monthly.mp4"


def record_solve(size_id=11, out_path=DEFAULT_OUT, click_delay_ms=0):
    url = f"https://www.puzzle-dominosa.com/?size={size_id}"

    def _play(page):
        task_str = page.evaluate("() => typeof task !== 'undefined' ? task : null")
        puzzle = DominosaPuzzle.from_task(task_str)
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")
        print(f"Solved {puzzle.height}x{puzzle.width} (max_pip={puzzle.max_pip}) in {solve_ms:.2f} ms ({len(sol)} dominoes)")
        frame_loc = page.locator(".pz-s-board-frame")
        pending = list(sol)
        for r_idx in range(4):
            if not pending:
                break
            for i, ((r1, c1), (r2, c2)) in enumerate(pending):
                if i % 30 == 0:
                    rect = frame_loc.bounding_box()
                    # width = height + 1 always on Dominosa, so cell_px = rect.width - rect.height
                    cell_px = rect["width"] - rect["height"]
                    pad_x = (rect["width"] - puzzle.width * cell_px) / 2.0
                    pad_y = (rect["height"] - puzzle.height * cell_px) / 2.0
                mx = rect["x"] + pad_x + ((c1 + c2) / 2.0 + 0.5) * cell_px
                my = rect["y"] + pad_y + ((r1 + r2) / 2.0 + 0.5) * cell_px
                page.mouse.click(mx, my)
                if click_delay_ms > 0:
                    page.wait_for_timeout(click_delay_ms)
            tiles = page.evaluate("() => Game.currentState.tiles")
            pending = [
                ((r1, c1), (r2, c2))
                for (r1, c1), (r2, c2) in pending
                if tiles[r1 * puzzle.width + c1] == 0
            ]
            print(f"Pass {r_idx + 1}: {len(pending)} remaining")

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path, viewport=(1280, 1280))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Dominosa board.")
    parser.add_argument("--size", type=int, default=11, help="11=40x40 Monthly, 4=20x20")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=0)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
