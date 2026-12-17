"""Thermometers puzzle solver using OR-Tools CP-SAT."""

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


class ThermometersPuzzle:
    """Thermometers puzzle: `col_clues`, `row_clues`, and `thermos` (each a list from bulb to tip)."""

    def __init__(self, col_clues, row_clues, thermos):
        self.col_clues = list(col_clues)
        self.row_clues = list(row_clues)
        self.thermos = [list(t) for t in thermos]
        self.width = len(self.col_clues)
        self.height = len(self.row_clues)

    @classmethod
    def from_task(cls, task, width, height):
        """Decode puzzle-thermometers.com `task` string (supports straight 1..4 and curved 5)."""
        parts = task.strip().split(";")
        clues = [int(x) for x in parts.pop(0).split("_")]
        col_clues = clues[:width]
        row_clues = clues[width : width + height]

        assigned = [False] * (width * height)
        thermos = []
        for r in range(height):
            for c in range(width):
                if assigned[r * width + c]:
                    continue
                if len(thermos) >= len(parts):
                    break
                nums = [int(x) for x in parts[len(thermos)].split(",")]
                g = nums.pop(0)
                f = nums[0] if nums else 0
                cells = []
                if 1 <= g <= 4:
                    for s in range(f):
                        if g == 1:
                            cells.append((r, c + s))
                        elif g == 2:
                            cells.append((r, c + f - 1 - s))
                        elif g == 3:
                            cells.append((r + s, c))
                        elif g == 4:
                            cells.append((r + f - 1 - s, c))
                elif g == 5:
                    cells = [(idx // width, idx % width) for idx in nums]
                for cr, cc in cells:
                    assigned[cr * width + cc] = True
                thermos.append(cells)

        return cls(col_clues=col_clues, row_clues=row_clues, thermos=thermos)

    def pretty_print(self):
        print("Col clues:", self.col_clues)
        print("Row clues:", self.row_clues)
        print("Thermos:", len(self.thermos))


def get_puzzle(puzzle_version):
    """Return a sample ThermometersPuzzle for the given `PuzzleVersion`."""
    if puzzle_version == PuzzleVersion.FOUR_BY_FOUR:
        return ThermometersPuzzle.from_task(
            "2_1_3_1_1_1_2_3;4,2;4,3;1,2;2,2;4,2;1,2;2,3",
            width=4,
            height=4,
        )
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Thermometers using OR-Tools CP-SAT."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    for r, target in enumerate(puzzle.row_clues):
        model.add(sum(x[get_cell_id(r, c)] for c in range(W)) == target)
    for c, target in enumerate(puzzle.col_clues):
        model.add(sum(x[get_cell_id(r, c)] for r in range(H)) == target)

    # Prefix property: bulb >= ... >= tip
    for thermo in puzzle.thermos:
        for i in range(len(thermo) - 1):
            r1, c1 = thermo[i]
            r2, c2 = thermo[i + 1]
            model.add(x[get_cell_id(r1, c1)] >= x[get_cell_id(r2, c2)])

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    """Solve `puzzle` using the requested `SolverVersion`."""
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FOUR_BY_FOUR)
    print_banner("Attempting to solve 4x4 Thermometers")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join("#" if sol[get_cell_id(r, c)] == 1 else "." for c in range(puzzle.width)))


if __name__ == "__main__":
    main()