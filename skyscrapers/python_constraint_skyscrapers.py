"""Skyscrapers puzzle solver using OR-Tools CP-SAT."""

from enum import Enum
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ortools.sat.python import cp_model

from common.cpsat import solve_cp_model
from common.grid import get_cell_id, print_banner
from common.puzzle_loop import decode_rle_cells


class PuzzleVersion(Enum):
    FOUR_BY_FOUR = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class SkyscrapersPuzzle:
    """Skyscrapers puzzle: `n`, `top`, `bottom`, `left`, `right` clues (0=none), and `locked` grid."""

    def __init__(self, n, top, bottom, left, right, locked=None):
        self.n = n
        self.width = n
        self.height = n
        self.top = list(top)
        self.bottom = list(bottom)
        self.left = list(left)
        self.right = list(right)
        self.locked = locked if locked is not None else [[0] * n for _ in range(n)]

    @classmethod
    def from_task(cls, task, width, height=None):
        n = width
        parts = task.strip().split(",")
        raw_clues = parts[0].split("/")
        if len(raw_clues) != 4 * n:
            raise ValueError(f"Expected {4 * n} clues, got {len(raw_clues)}")
        clues = [int(v) if v else 0 for v in raw_clues]
        top = clues[0:n]
        bottom = clues[n : 2 * n]
        left = clues[2 * n : 3 * n]
        right = clues[3 * n : 4 * n]
        locked = [[0] * n for _ in range(n)]
        if len(parts) > 1 and parts[1]:
            cells = decode_rle_cells(parts[1], blank_val=0)
            if len(cells) != n * n:
                raise ValueError(f"Expected {n * n} locked cells, got {len(cells)}")
            locked = [cells[r * n : (r + 1) * n] for r in range(n)]
        return cls(n, top, bottom, left, right, locked=locked)

    def pretty_print(self):
        print("Top:", self.top, "Bottom:", self.bottom)
        print("Left:", self.left, "Right:", self.right)


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FOUR_BY_FOUR:
        return SkyscrapersPuzzle.from_task("4/2/2/1/1/2/3/3/4/2/2/1/1/2/3/3", width=4, height=4)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def _add_visibility(model, line, target, n, prefix):
    if target <= 0:
        return
    pmax = [line[0]]
    vis = [1]
    for i in range(1, n):
        v = model.new_bool_var(f"{prefix}_v_{i}")
        model.add(line[i] > pmax[-1]).only_enforce_if(v)
        model.add(line[i] < pmax[-1]).only_enforce_if(v.negated())
        vis.append(v)
        if i < n - 1:
            pm = model.new_int_var(1, n, f"{prefix}_pm_{i}")
            model.add_max_equality(pm, [pmax[-1], line[i]])
            pmax.append(pm)
    model.add(sum(vis) == target)


def solve_cpsat(puzzle):
    """Solve Skyscrapers using OR-Tools CP-SAT. Returns `{cid: 1..N}`."""
    N = puzzle.n
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_int_var(1, N, get_cell_id(r, c))
        for r in range(N)
        for c in range(N)
    }

    # 1. Locked cells
    for r in range(N):
        for c in range(N):
            if puzzle.locked[r][c] > 0:
                model.add(x[get_cell_id(r, c)] == puzzle.locked[r][c])

    # 2. Latin square
    for r in range(N):
        row = [x[get_cell_id(r, c)] for c in range(N)]
        model.add_all_different(row)
        _add_visibility(model, row, puzzle.left[r], N, f"L{r}")
        _add_visibility(model, list(reversed(row)), puzzle.right[r], N, f"R{r}")

    for c in range(N):
        col = [x[get_cell_id(r, c)] for r in range(N)]
        model.add_all_different(col)
        _add_visibility(model, col, puzzle.top[c], N, f"T{c}")
        _add_visibility(model, list(reversed(col)), puzzle.bottom[c], N, f"B{c}")

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FOUR_BY_FOUR)
    print_banner("Attempting to solve 4x4 Skyscrapers")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.n):
            print(" ".join(str(sol[get_cell_id(r, c)]) for c in range(puzzle.n)))


if __name__ == "__main__":
    main()
