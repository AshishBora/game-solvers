"""Norinori puzzle solver using OR-Tools CP-SAT."""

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
    SIX_BY_SIX = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class NorinoriPuzzle:
    """Norinori puzzle defined by an `H x W` grid of region IDs."""

    def __init__(self, areas):
        self.areas = areas
        self.height = len(areas)
        self.width = len(areas[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height):
        vals = [int(x) for x in task.strip().split(",")]
        if len(vals) != width * height:
            raise ValueError(f"Expected {width * height} region IDs, got {len(vals)}")
        return cls([vals[r * width : (r + 1) * width] for r in range(height)])

    def pretty_print(self):
        for row in self.areas:
            print(" ".join(f"{v:>2}" for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.SIX_BY_SIX:
        return NorinoriPuzzle.from_task(
            "1,1,1,1,1,1,1,1,2,1,3,4,1,5,2,2,3,4,5,5,2,4,4,4,5,4,4,4,4,6,5,5,7,7,6,6",
            width=6,
            height=6,
        )
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Norinori using OR-Tools CP-SAT. Returns `{cid: 0|1}` (1=shaded)."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    regions = {}
    for r in range(H):
        for c in range(W):
            regions.setdefault(puzzle.areas[r][c], []).append((r, c))

    # 1. Each region has exactly 2 shaded cells
    for cells in regions.values():
        model.add(sum(x[get_cell_id(r, c)] for r, c in cells) == 2)

    # 2. Every shaded cell has exactly 1 orthogonally adjacent shaded cell (dominoes)
    for r in range(H):
        for c in range(W):
            nbrs = [
                x[get_cell_id(r + dr, c + dc)]
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
                if 0 <= r + dr < H and 0 <= c + dc < W
            ]
            model.add(sum(nbrs) == 1).only_enforce_if(x[get_cell_id(r, c)])

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
    print_banner("Attempting to solve 6x6 Norinori")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join("#" if sol[get_cell_id(r, c)] == 1 else "." for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
