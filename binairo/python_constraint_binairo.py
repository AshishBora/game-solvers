"""Binairo (Takuzu) puzzle solver using OR-Tools CP-SAT."""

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
    SIX_BY_SIX = 1
    EIGHT_BY_EIGHT = 2


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class BinairoPuzzle:
    """Binairo puzzle on an `H x W` grid: -1=empty, 0=white, 1=black."""

    def __init__(self, grid):
        self.grid = grid
        self.height = len(grid)
        self.width = len(grid[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height):
        """Decode puzzle-binairo.com `task` string (`0`, `1`, `a..z` blanks)."""
        cells = decode_rle_cells(task, blank_val=-1)
        if len(cells) != width * height:
            raise ValueError(f"Expected {width * height} cells, got {len(cells)}")
        grid = [cells[r * width : (r + 1) * width] for r in range(height)]
        return cls(grid)

    def pretty_print(self):
        symbols = {-1: ".", 0: "O", 1: "#"}
        for row in self.grid:
            print(" ".join(symbols[v] for v in row))


def get_puzzle(puzzle_version):
    """Return a sample BinairoPuzzle for the given `PuzzleVersion`."""
    if puzzle_version == PuzzleVersion.SIX_BY_SIX:
        return BinairoPuzzle.from_task("e1d0a0a1g0c0a010a0c", width=6, height=6)
    if puzzle_version == PuzzleVersion.EIGHT_BY_EIGHT:
        return BinairoPuzzle.from_task("j00f1b0b1b11b0d", width=6, height=6)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Binairo using OR-Tools CP-SAT."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    # 1. Given clues
    for r in range(H):
        for c in range(W):
            val = puzzle.grid[r][c]
            if val in (0, 1):
                model.add(x[get_cell_id(r, c)] == val)

    # 2. Equal 0s and 1s per row & col
    for r in range(H):
        model.add(sum(x[get_cell_id(r, c)] for c in range(W)) == W // 2)
    for c in range(W):
        model.add(sum(x[get_cell_id(r, c)] for r in range(H)) == H // 2)

    # 3. No three adjacent identical values
    for r in range(H):
        for c in range(W - 2):
            triple = [x[get_cell_id(r, c + k)] for k in range(3)]
            model.add(sum(triple) >= 1)
            model.add(sum(triple) <= 2)
    for r in range(H - 2):
        for c in range(W):
            triple = [x[get_cell_id(r + k, c)] for k in range(3)]
            model.add(sum(triple) >= 1)
            model.add(sum(triple) <= 2)

    # 4. Unique rows and unique columns
    for r1 in range(H):
        for r2 in range(r1 + 1, H):
            diffs = []
            for c in range(W):
                d = model.new_bool_var(f"dr_{r1}_{r2}_{c}")
                model.add(x[get_cell_id(r1, c)] != x[get_cell_id(r2, c)]).only_enforce_if(d)
                diffs.append(d)
            model.add(sum(diffs) >= 1)

    for c1 in range(W):
        for c2 in range(c1 + 1, W):
            diffs = []
            for r in range(H):
                d = model.new_bool_var(f"dc_{c1}_{c2}_{r}")
                model.add(x[get_cell_id(r, c1)] != x[get_cell_id(r, c2)]).only_enforce_if(d)
                diffs.append(d)
            model.add(sum(diffs) >= 1)

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    """Solve `puzzle` using the requested `SolverVersion`."""
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
    print_banner("Attempting to solve 6x6 Binairo")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is None:
        print("No solution found.")
    else:
        for r in range(puzzle.height):
            print(" ".join(str(sol[get_cell_id(r, c)]) for c in range(puzzle.width)))


if __name__ == "__main__":
    main()