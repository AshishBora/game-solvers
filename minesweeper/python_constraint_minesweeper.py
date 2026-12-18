"""Minesweeper logic puzzle solver using OR-Tools CP-SAT."""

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
    FIVE_BY_FIVE = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class MinesweeperPuzzle:
    """Minesweeper puzzle on an `H x W` grid: -1=unknown, 0..8=adjacent mine count."""

    def __init__(self, grid):
        self.grid = grid
        self.height = len(grid)
        self.width = len(grid[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height):
        cells = decode_rle_cells(task, blank_val=-1)
        if len(cells) != width * height:
            raise ValueError(f"Expected {width * height} cells, got {len(cells)}")
        return cls([cells[r * width : (r + 1) * width] for r in range(height)])

    def pretty_print(self):
        for row in self.grid:
            print(" ".join("." if v == -1 else str(v) for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE:
        return MinesweeperPuzzle.from_task("f3b1a1a1b111a11c", width=5, height=5)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Minesweeper using OR-Tools CP-SAT. Returns `{cid: 0|1}` (1=mine)."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    for r in range(H):
        for c in range(W):
            clue = puzzle.grid[r][c]
            if clue >= 0:
                model.add(x[get_cell_id(r, c)] == 0)
                nbrs = [
                    x[get_cell_id(r + dr, c + dc)]
                    for dr in (-1, 0, 1)
                    for dc in (-1, 0, 1)
                    if (dr != 0 or dc != 0) and 0 <= r + dr < H and 0 <= c + dc < W
                ]
                model.add(sum(nbrs) == clue)

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
    print_banner("Attempting to solve 5x5 Minesweeper")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(
                " ".join(
                    "*" if sol[get_cell_id(r, c)] == 1 else str(puzzle.grid[r][c] if puzzle.grid[r][c] >= 0 else ".")
                    for c in range(puzzle.width)
                )
            )


if __name__ == "__main__":
    main()
