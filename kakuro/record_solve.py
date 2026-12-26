"""Record a video of Playwright solving a live puzzle-kakuro.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from common.record import record_puzzle_solve
from kakuro.python_constraint_kakuro import KakuroPuzzle, SolverVersion, solve

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "kakuro_62x62_monthly.mp4"


def record_solve(size_id=17, out_path=DEFAULT_OUT, click_delay_ms=0):
    url = f"https://www.puzzle-kakuro.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            "() => ({ task: typeof task !== 'undefined' ? task : null, width: Game?.puzzleWidth || 62, height: Game?.puzzleHeight || 62 })"
        )
        puzzle = KakuroPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")
        print(f"Solved {puzzle.width}x{puzzle.height} in {solve_ms:.2f} ms ({len(puzzle.playable)} cells)")
        # Select each cell via Game.engine.selection.set and set its digit cleanly
        for i, (r, c) in enumerate(puzzle.playable):
            val = sol[get_cell_id(r, c)]
            page.evaluate(
                "([r, c, v]) => { Game.engine.selection.set([{row: r, col: c}]); Game.setNumber(v, false); }",
                [r, c, val],
            )
            if click_delay_ms > 0:
                page.wait_for_timeout(click_delay_ms)
            elif i % 30 == 0:
                page.wait_for_timeout(15)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path, viewport=(1280, 1280))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Kakuro board.")
    parser.add_argument("--size", type=int, default=17, help="17=62x62 Monthly, 14=30x30 Hard")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=0)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
