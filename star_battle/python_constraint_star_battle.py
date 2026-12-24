"""Star Battle puzzle solver using OR-Tools CP-SAT."""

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
    FIVE_BY_FIVE = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class StarBattlePuzzle:
    """Star Battle puzzle: `areas` (H x W region IDs) and `stars` per row/col/region."""

    def __init__(self, areas, stars=1):
        self.areas = areas
        self.stars = stars
        self.height = len(areas)
        self.width = len(areas[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height, stars=1):
        vals = [int(x) for x in task.strip().split(",")]
        if len(vals) != width * height:
            raise ValueError(f"Expected {width * height} cells, got {len(vals)}")
        return cls([vals[r * width : (r + 1) * width] for r in range(height)], stars=stars)

    def pretty_print(self):
        print(f"Star Battle {self.height}x{self.width} ({self.stars}★)")
        for row in self.areas:
            print(" ".join(f"{v:>2}" for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE:
        return StarBattlePuzzle.from_task(
            "1,2,2,2,2,1,1,1,2,2,3,1,1,2,2,3,1,1,4,4,3,5,5,4,4",
            width=5,
            height=5,
            stars=1,
        )
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Star Battle using OR-Tools CP-SAT. Returns `{cid: 0|1}` (1=star)."""
    H, W, K = puzzle.height, puzzle.width, puzzle.stars
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    # 1. Exact K stars per row, column, and region
    for r in range(H):
        model.add(sum(x[get_cell_id(r, c)] for c in range(W)) == K)
    for c in range(W):
        model.add(sum(x[get_cell_id(r, c)] for r in range(H)) == K)

    regions = {}
    for r in range(H):
        for c in range(W):
            regions.setdefault(puzzle.areas[r][c], []).append((r, c))
    for cells in regions.values():
        model.add(sum(x[get_cell_id(r, c)] for r, c in cells) == K)

    # 2. No two stars touch orthogonally or diagonally (at most 1 star per 2x2 block)
    for r in range(H - 1):
        for c in range(W - 1):
            model.add(
                x[get_cell_id(r, c)]
                + x[get_cell_id(r + 1, c)]
                + x[get_cell_id(r, c + 1)]
                + x[get_cell_id(r + 1, c + 1)]
                <= 1
            )

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
    print_banner("Attempting to solve 5x5 Star Battle")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join("*" if sol[get_cell_id(r, c)] == 1 else "." for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
