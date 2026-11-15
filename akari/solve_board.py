"""Solve an Akari grid passed as JSON and print bulb [row, col] coordinates."""

import argparse
import json
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from akari.python_constraint_akari import AkariPuzzle, SolverVersion, solve
from common.grid import get_cell_id


def solve_grid(grid, solver_version=SolverVersion.V5):
    """Return list of [row, col] bulb coordinates for `grid`, or None if unsolvable."""
    puzzle = AkariPuzzle(grid)
    sol = solve(puzzle, solver_version)
    if sol is None:
        return None
    n = puzzle.n
    return [
        [i, j]
        for i in range(n)
        for j in range(n)
        if grid[i][j] == 6 and sol[get_cell_id(i, j)] == 1
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Solve an Akari JSON grid.")
    parser.add_argument(
        "--grid",
        type=str,
        default=None,
        help="JSON 2D array of 0-6 cell codes (reads stdin if omitted).",
    )
    args = parser.parse_args()
    raw = args.grid if args.grid is not None else sys.stdin.read()
    bulbs = solve_grid(json.loads(raw))
    if bulbs is None:
        sys.exit("No solution found.")
    print(json.dumps(bulbs))
