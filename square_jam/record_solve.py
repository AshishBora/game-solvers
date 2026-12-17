"""Record a video of Playwright solving a live puzzle-square-jam.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.record import record_puzzle_solve
from square_jam.python_constraint_square_jam import (
    SolverVersion,
    SquareJamPuzzle,
    solve,
)

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "square_jam_20x20.mp4"


def record_solve(size_id=6, out_path=DEFAULT_OUT, click_delay_ms=10):
    """Open puzzle-square-jam.com/?size=<size_id>, solve it, and save a video."""
    url = f"https://www.puzzle-square-jam.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || 25,
                height: Game?.puzzleHeight || 25,
            })"""
        )
        puzzle = SquareJamPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")

        H, W = puzzle.height, puzzle.width
        owner = [[-1] * W for _ in range(H)]
        for idx, (r0, c0, s) in enumerate(sol):
            for r in range(r0, r0 + s):
                for c in range(c0, c0 + s):
                    owner[r][c] = idx

        frame_rect = page.locator(".pz-s-board-frame").bounding_box()
        cw = frame_rect["width"] / W
        ch = frame_rect["height"] / H

        edges = 0
        # Vertical borders between (r, c) and (r, c+1)
        for r in range(H):
            for c in range(W - 1):
                if owner[r][c] != owner[r][c + 1]:
                    page.mouse.click(frame_rect["x"] + (c + 1.0) * cw, frame_rect["y"] + (r + 0.5) * ch)
                    edges += 1
                    if click_delay_ms > 0:
                        page.wait_for_timeout(click_delay_ms)

        # Horizontal borders between (r, c) and (r+1, c)
        for r in range(H - 1):
            for c in range(W):
                if owner[r][c] != owner[r + 1][c]:
                    page.mouse.click(frame_rect["x"] + (c + 0.5) * cw, frame_rect["y"] + (r + 1.0) * ch)
                    edges += 1
                    if click_delay_ms > 0:
                        page.wait_for_timeout(click_delay_ms)

        print(f"Solved {W}x{H} in {solve_ms:.2f} ms ({len(sol)} squares, {edges} edges)")

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Square Jam board.")
    parser.add_argument("--size", type=int, default=6, help="puzzle-square-jam.com size ID (6=20x20 Easy)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=10)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
