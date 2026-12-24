"""Record a video of Playwright solving a live puzzle-star-battle.com board."""

import argparse
from pathlib import Path
import re
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from common.record import record_puzzle_solve, set_cell_states
from star_battle.python_constraint_star_battle import (
    SolverVersion,
    StarBattlePuzzle,
    solve,
)

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "star_battle_25x25_6_monthly.mp4"


def record_solve(size_id=11, out_path=DEFAULT_OUT, click_delay_ms=5):
    url = f"https://www.puzzle-star-battle.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || 25,
                height: Game?.puzzleHeight || 25,
            })"""
        )
        s_match = re.search(r"stars:\s*(\d+)", page.content())
        stars = int(s_match.group(1)) if s_match else 6
        puzzle = StarBattlePuzzle.from_task(
            meta["task"], width=meta["width"], height=meta["height"], stars=stars
        )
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
        print(f"Solved {puzzle.width}x{puzzle.height} ({stars}★) in {solve_ms:.2f} ms ({len(wants)} stars)")
        set_cell_states(page, puzzle.width, puzzle.height, wants, delay_ms=click_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Star Battle board.")
    parser.add_argument("--size", type=int, default=11, help="puzzle-star-battle.com size ID (11=25x25/6★ Monthly)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=5)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
