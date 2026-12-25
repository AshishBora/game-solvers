"""Futoshiki puzzle solver using OR-Tools CP-SAT."""

from enum import Enum
from pathlib import Path
import re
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


class FutoshikiPuzzle:
    """Futoshiki puzzle: `n`, `givens` (`n x n`, 0=empty), and `inequalities` as `((gr, gc), (sr, sc))` where g > s."""

    def __init__(self, n, givens, inequalities):
        self.n = n
        self.width = n
        self.height = n
        self.givens = [list(row) for row in givens]
        self.inequalities = list(inequalities)

    @classmethod
    def from_task(cls, task, width, height=None):
        n = width
        tokens = task.strip().split(",")
        givens = [[0] * n for _ in range(n)]
        inequalities = []
        for u in range(n * n):
            tok = tokens[u].strip() if u < len(tokens) else ""
            r, c = divmod(u, n)
            m = re.match(r"(\d+)", tok)
            givens[r][c] = int(m.group(1)) if m else 0
            if "L" in tok and c > 0:
                inequalities.append(((r, c), (r, c - 1)))
            if "R" in tok and c < n - 1:
                inequalities.append(((r, c), (r, c + 1)))
            if "U" in tok and r > 0:
                inequalities.append(((r, c), (r - 1, c)))
            if "D" in tok and r < n - 1:
                inequalities.append(((r, c), (r + 1, c)))
        return cls(n, givens, inequalities)

    def pretty_print(self):
        for r in range(self.n):
            print(" ".join(str(v) if v else "." for v in self.givens[r]))
        print(f"Inequalities ({len(self.inequalities)}): {self.inequalities[:10]}")


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FOUR_BY_FOUR:
        return FutoshikiPuzzle.from_task(
            "0,0,0,0,3R,0D,0,0U,0,0,0,0,0,0,0,0L,", width=4, height=4
        )
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Futoshiki using OR-Tools CP-SAT. Returns `{cid: 1..N}`."""
    n = puzzle.n
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_int_var(1, n, get_cell_id(r, c))
        for r in range(n)
        for c in range(n)
    }

    for r in range(n):
        for c in range(n):
            if puzzle.givens[r][c] > 0:
                model.add(x[get_cell_id(r, c)] == puzzle.givens[r][c])

    for r in range(n):
        model.add_all_different([x[get_cell_id(r, c)] for c in range(n)])
    for c in range(n):
        model.add_all_different([x[get_cell_id(r, c)] for r in range(n)])

    for (gr, gc), (sr, sc) in puzzle.inequalities:
        model.add(x[get_cell_id(gr, gc)] > x[get_cell_id(sr, sc)])

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FOUR_BY_FOUR)
    print_banner("Attempting to solve 4x4 Futoshiki")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.n):
            print(" ".join(str(sol[get_cell_id(r, c)]) for c in range(puzzle.n)))


if __name__ == "__main__":
    main()
