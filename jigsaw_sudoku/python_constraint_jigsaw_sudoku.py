"""Jigsaw Sudoku puzzle solver using OR-Tools CP-SAT."""

from collections import defaultdict
from enum import Enum
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ortools.sat.python import cp_model

from common.cpsat import solve_cp_model
from common.grid import get_cell_id, print_banner


def _decode_multidigit_rle(rle, blank_val=0):
    cells = []
    i, n = 0, len(rle)
    while i < n:
        ch = rle[i]
        if "a" <= ch <= "z":
            cells.extend([blank_val] * (ord(ch) - ord("a") + 1))
            i += 1
        elif ch == "_":
            i += 1
        elif ch.isdigit():
            j = i
            while j < n and rle[j].isdigit():
                j += 1
            cells.append(int(rle[i:j]))
            i = j
        else:
            raise ValueError(f"Unknown RLE char: {ch!r}")
    return cells


class PuzzleVersion(Enum):
    FIVE_BY_FIVE = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class JigsawSudokuPuzzle:
    """Jigsaw Sudoku puzzle: `n`, `givens` (`n x n`), and `regions` (`n x n` region IDs)."""

    def __init__(self, n, givens, regions):
        self.n = n
        self.width = n
        self.height = n
        self.givens = [list(row) for row in givens]
        self.regions = [list(row) for row in regions]

    @classmethod
    def from_task(cls, task, width, height=None):
        n = width
        givens_str, reg_str = task.strip().split(";", 1)
        g_flat = _decode_multidigit_rle(givens_str, blank_val=0)
        if len(g_flat) < n * n:
            g_flat.extend([0] * (n * n - len(g_flat)))
        r_flat = [int(v) for v in reg_str.split(",") if v]
        if len(r_flat) != n * n:
            raise ValueError(f"Expected {n * n} region IDs, got {len(r_flat)}")
        givens = [g_flat[r * n : (r + 1) * n] for r in range(n)]
        regions = [r_flat[r * n : (r + 1) * n] for r in range(n)]
        return cls(n, givens, regions)

    def pretty_print(self):
        for r in range(self.n):
            print(" ".join(str(v) if v else "." for v in self.givens[r]))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE:
        return JigsawSudokuPuzzle.from_task(
            "g1_4a2c4a5_3g;1,2,3,3,3,1,2,3,3,4,1,2,2,2,4,1,1,5,5,4,5,5,5,4,4",
            width=5,
            height=5,
        )
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Jigsaw Sudoku using OR-Tools CP-SAT. Returns `{cid: 1..N}`."""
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

    by_region = defaultdict(list)
    for r in range(n):
        for c in range(n):
            by_region[puzzle.regions[r][c]].append(x[get_cell_id(r, c)])
    for cells in by_region.values():
        model.add_all_different(cells)

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
    print_banner("Attempting to solve 5x5 Jigsaw Sudoku")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.n):
            print(" ".join(str(sol[get_cell_id(r, c)]) for c in range(puzzle.n)))


if __name__ == "__main__":
    main()
