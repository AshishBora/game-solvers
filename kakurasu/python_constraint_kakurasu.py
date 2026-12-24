"""Kakurasu puzzle solver using OR-Tools CP-SAT."""

from enum import Enum
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ortools.sat.python import cp_model

from common.cpsat import solve_cp_model
from common.grid import get_cell_id, print_banner


class PuzzleVersion(Enum):
    FOUR_BY_FOUR = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class KakurasuPuzzle:
    """Kakurasu puzzle: `col_clues` (weighted vertical sums), `row_clues` (weighted horizontal sums)."""

    def __init__(self, col_clues, row_clues):
        self.col_clues = list(col_clues)
        self.row_clues = list(row_clues)
        self.width = len(self.col_clues)
        self.height = len(self.row_clues)

    @classmethod
    def from_task(cls, task, width, height):
        vals = [int(v) for v in task.strip().split("/")]
        if len(vals) != width + height:
            raise ValueError(f"Expected {width + height} clues, got {len(vals)}")
        return cls(vals[:width], vals[width:])

    def pretty_print(self):
        print("Col:", self.col_clues)
        print("Row:", self.row_clues)


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FOUR_BY_FOUR:
        return KakurasuPuzzle.from_task("4/6/4/5/9/2/5/5", width=4, height=4)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Kakurasu using OR-Tools CP-SAT. Returns `{cid: 0|1}` (1=shaded)."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    for r, target in enumerate(puzzle.row_clues):
        model.add(sum((c + 1) * x[get_cell_id(r, c)] for c in range(W)) == target)
    for c, target in enumerate(puzzle.col_clues):
        model.add(sum((r + 1) * x[get_cell_id(r, c)] for r in range(H)) == target)

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FOUR_BY_FOUR)
    print_banner("Attempting to solve 4x4 Kakurasu")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join("#" if sol[get_cell_id(r, c)] == 1 else "." for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
