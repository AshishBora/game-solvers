"""Solve a Nonogram passed as JSON clues or a task string and print [row, col] filled cells."""

import argparse
import json
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from nonograms.python_constraint_nonograms import (
    NonogramPuzzle,
    SolverVersion,
    solve,
)


def solve_clues(row_clues, col_clues, solver_version=SolverVersion.V2):
    """Return list of [row, col] coordinates to fill black, or None if unsolvable."""
    puzzle = NonogramPuzzle(row_clues=row_clues, col_clues=col_clues)
    sol = solve(puzzle, solver_version)
    if sol is None:
        return None
    return [
        [i, j]
        for i in range(puzzle.height)
        for j in range(puzzle.width)
        if sol[get_cell_id(i, j)] == 1
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Solve a Nonogram JSON board.")
    parser.add_argument(
        "--clues",
        type=str,
        default=None,
        help='JSON object {"row_clues": [[...]], "col_clues": [[...]]} (reads stdin if omitted).',
    )
    args = parser.parse_args()
    raw = args.clues if args.clues is not None else sys.stdin.read()
    payload = json.loads(raw)
    cells = solve_clues(payload["row_clues"], payload["col_clues"])
    if cells is None:
        sys.exit("No solution found.")
    print(json.dumps(cells))
