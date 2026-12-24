"""Aquarium puzzle solver using OR-Tools CP-SAT."""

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


class AquariumPuzzle:
    """Aquarium puzzle: `col_clues`, `row_clues`, `areas` (H x W aquarium IDs)."""

    def __init__(self, col_clues, row_clues, areas):
        self.col_clues = list(col_clues)
        self.row_clues = list(row_clues)
        self.areas = areas
        self.width = len(self.col_clues)
        self.height = len(self.row_clues)

    @classmethod
    def from_task(cls, task, width, height):
        p0, p1 = task.strip().split(";")
        clues = [int(x) for x in p0.split("_")]
        col_clues = clues[:width]
        row_clues = clues[width : width + height]
        vals = [int(x) for x in p1.split(",")]
        if len(vals) != width * height:
            raise ValueError(f"Expected {width * height} cells, got {len(vals)}")
        areas = [vals[r * width : (r + 1) * width] for r in range(height)]
        return cls(col_clues, row_clues, areas)

    def pretty_print(self):
        print("Col:", self.col_clues)
        print("Row:", self.row_clues)
        for row in self.areas:
            print(" ".join(f"{v:>2}" for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.SIX_BY_SIX:
        return AquariumPuzzle.from_task(
            "2_1_4_5_5_5_5_4_4_3_5_1;1,2,2,2,2,3,1,1,2,3,3,3,1,1,2,2,3,4,1,1,1,3,3,4,1,5,1,6,6,6,1,5,5,5,5,5",
            width=6,
            height=6,
        )
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Aquarium using OR-Tools CP-SAT. Returns `{cid: 0|1}` (1=water)."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()

    # One BoolVar per (region, row) enforces uniform water level across each aquarium row
    reg_rows = {}
    lvl = {}
    x = {}
    for r in range(H):
        for c in range(W):
            aid = puzzle.areas[r][c]
            key = (aid, r)
            if key not in lvl:
                lvl[key] = model.new_bool_var(f"lvl_{aid}_{r}")
                reg_rows.setdefault(aid, []).append(r)
            x[get_cell_id(r, c)] = lvl[key]

    # Gravity: within each aquarium, water settles to lower (larger-index) rows
    for aid, rows in reg_rows.items():
        rows = sorted(rows)
        for r1, r2 in zip(rows, rows[1:]):
            model.add(lvl[(aid, r1)] <= lvl[(aid, r2)])

    # Row & column water counts
    for r, target in enumerate(puzzle.row_clues):
        model.add(sum(x[get_cell_id(r, c)] for c in range(W)) == target)
    for c, target in enumerate(puzzle.col_clues):
        model.add(sum(x[get_cell_id(r, c)] for r in range(H)) == target)

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
    print_banner("Attempting to solve 6x6 Aquarium")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join("~" if sol[get_cell_id(r, c)] == 1 else "." for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
