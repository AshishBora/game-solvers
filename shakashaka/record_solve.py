"""Record a video of Playwright solving a live puzzle-shakashaka.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from common.record import record_puzzle_solve
from shakashaka.python_constraint_shakashaka import (
    ShakashakaPuzzle,
    SolverVersion,
    solve,
)

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "shakashaka_25x25.mp4"


def record_solve(size_id=4, out_path=DEFAULT_OUT, click_delay_ms=5):
    """Open puzzle-shakashaka.com/?size=<size_id>, solve it, and save a video."""
    url = f"https://www.puzzle-shakashaka.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || 25,
                height: Game?.puzzleHeight || 25,
            })"""
        )
        puzzle = ShakashakaPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")

        targets = [
            (r, c, sol[get_cell_id(r, c)])
            for r in range(puzzle.height)
            for c in range(puzzle.width)
            if puzzle.grid[r][c] == -1 and sol[get_cell_id(r, c)] > 0
        ]
        print(f"Solved {puzzle.width}x{puzzle.height} in {solve_ms:.2f} ms ({len(targets)} triangles)")

        frame_rect = page.locator(".pz-s-board-frame").bounding_box()
        cw = frame_rect["width"] / puzzle.width
        ch = frame_rect["height"] / puzzle.height

        for r, c, want in targets:
            cx = frame_rect["x"] + (c + 0.5) * cw
            cy = frame_rect["y"] + (r + 0.5) * ch
            for _ in range(6):
                try:
                    cur = page.evaluate(f"() => Game.currentState.cellStatus[{r}][{c}]")
                except Exception:
                    return
                if cur == want:
                    break
                page.mouse.click(cx, cy)
                if click_delay_ms > 0:
                    page.wait_for_timeout(click_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Shakashaka board.")
    parser.add_argument("--size", type=int, default=4, help="puzzle-shakashaka.com size ID (4=25x25)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=5)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
