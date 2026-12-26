"""Renzoku puzzle solver using OR-Tools CP-SAT."""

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


class RenzokuPuzzle:
    """Renzoku puzzle: `n`, `givens` (`n x n`), and `dots` set of `((r1, c1), (r2, c2))` consecutive pairs."""

    def __init__(self, n, givens, dots):
        self.n = n
        self.width = n
        self.height = n
        self.givens = [list(row) for row in givens]
        self.dots = set(dots)

    @classmethod
    def from_task(cls, task, width, height=None):
        n = width
        tokens = task.strip().split(",")
        givens = [[0] * n for _ in range(n)]
        dots = set()
        for u in range(n * n):
            tok = tokens[u].strip() if u < len(tokens) else ""
            r, c = divmod(u, n)
            m = re.match(r"(\d+)", tok)
            givens[r][c] = int(m.group(1)) if m else 0
            if "R" in tok and c < n - 1:
                dots.add(((r, c), (r, c + 1)))
            if "D" in tok and r < n - 1:
                dots.add(((r, c), (r + 1, c)))
        return cls(n, givens, dots)

    def pretty_print(self):
        for r in range(self.n):
            print(" ".join(str(v) if v else "." for v in self.givens[r]))
        print(f"Dots: {len(self.dots)}")


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FOUR_BY_FOUR:
        return RenzokuPuzzle.from_task(
            "4,0RD,0DL,0,0RD,0UL,0UR,3DL,0UR,0DL,0RD,0UL,0,0UR,0UL,4,", width=4, height=4
        )
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Renzoku using OR-Tools CP-SAT. Returns `{cid: 1..N}`."""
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

    consec_pairs = [(v, v + 1) for v in range(1, n)] + [(v + 1, v) for v in range(1, n)]
    for r in range(n):
        for c in range(n):
            if c + 1 < n:
                pair = [x[get_cell_id(r, c)], x[get_cell_id(r, c + 1)]]
                if ((r, c), (r, c + 1)) in puzzle.dots:
                    model.add_allowed_assignments(pair, consec_pairs)
                else:
                    model.add_forbidden_assignments(pair, consec_pairs)
            if r + 1 < n:
                pair = [x[get_cell_id(r, c)], x[get_cell_id(r + 1, c)]]
                if ((r, c), (r + 1, c)) in puzzle.dots:
                    model.add_allowed_assignments(pair, consec_pairs)
                else:
                    model.add_forbidden_assignments(pair, consec_pairs)

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FOUR_BY_FOUR)
    print_banner("Attempting to solve 4x4 Renzoku")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.n):
            print(" ".join(str(sol[get_cell_id(r, c)]) for c in range(puzzle.n)))


if __name__ == "__main__":
    main()
