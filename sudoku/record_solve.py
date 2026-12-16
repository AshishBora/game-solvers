"""Record a video of Playwright solving a live Classic or Killer Sudoku board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from common.puzzle_loop import decode_rle_cells
from common.record import fill_pz_grid, record_puzzle_solve
from sudoku.python_constraint_sudoku import (
    KillerSudokuPuzzle,
    SolverVersion,
    SudokuPuzzle,
    solve,
)

DEFAULT_DIR = Path(__file__).resolve().parent / "recordings"


def _decode_rle_grid(rle):
    """Decode RLE digits into a 9x9 grid."""
    cells = decode_rle_cells(rle, blank_val=0)
    cells.extend([0] * (81 - len(cells)))
    return [cells[r * 9 : (r + 1) * 9] for r in range(9)]


def _decode_killer_task(task_str):
    """Decode puzzle-killer-sudoku.com `task` string into `(grid, cages)`."""
    p0, p1, p2 = task_str.split(";")
    grid = _decode_rle_grid(p0)
    cage_ids = [int(x) for x in p1.split(",")]
    cage_cells = {}
    for idx, cid in enumerate(cage_ids):
        cage_cells.setdefault(cid, []).append((idx // 9, idx % 9))

    cage_sums = {}
    idx = 0
    i = 0
    while i < len(p2):
        ch = p2[i]
        if "a" <= ch <= "z":
            idx += ord(ch) - ord("a") + 1
            i += 1
        elif ch == "_":
            i += 1
        elif ch.isdigit():
            j = i
            while j < len(p2) and p2[j].isdigit():
                j += 1
            cage_sums[cage_ids[idx]] = int(p2[i:j])
            idx += 1
            i = j

    cages = [(cage_sums[cid], cells) for cid, cells in cage_cells.items()]
    return grid, cages


def record_solve(mode="classic", size_id=None, out_path=None, click_delay_ms=25):
    """Open puzzle-sudoku.com or puzzle-killer-sudoku.com, solve it, and save a video."""
    if mode == "classic":
        size_id = 5 if size_id is None else size_id
        url = f"https://www.puzzle-sudoku.com/?size={size_id}"
        out_path = DEFAULT_DIR / "sudoku_evil.mp4" if out_path is None else Path(out_path)
    elif mode == "killer":
        size_id = 8 if size_id is None else size_id
        url = f"https://www.puzzle-killer-sudoku.com/?size={size_id}"
        out_path = DEFAULT_DIR / "killer_sudoku_hard.mp4" if out_path is None else Path(out_path)
    else:
        raise ValueError(f"Unknown mode: {mode}")

    def _play(page):
        task_str = page.evaluate("() => typeof task !== 'undefined' ? task : null")
        if not task_str:
            raise RuntimeError("Could not read task from page")

        if mode == "classic":
            grid = _decode_rle_grid(task_str)
            puzzle = SudokuPuzzle(grid)
        else:
            grid, cages = _decode_killer_task(task_str)
            puzzle = KillerSudokuPuzzle(grid, cages)

        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V2)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")

        moves = [
            (r, c, sol[get_cell_id(r, c)])
            for r in range(9)
            for c in range(9)
            if grid[r][c] == 0
        ]
        print(f"Solved {mode} Sudoku in {solve_ms:.2f} ms ({len(moves)} cells to fill)")
        fill_pz_grid(page, 9, moves, delay_ms=click_delay_ms)

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving Classic or Killer Sudoku.")
    parser.add_argument("--mode", choices=["classic", "killer"], default="classic")
    parser.add_argument("--size", type=int, default=None)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--delay-ms", type=int, default=25)
    args = parser.parse_args()
    record_solve(mode=args.mode, size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)