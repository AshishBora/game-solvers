"""Stitches puzzle solver using OR-Tools CP-SAT."""

from enum import Enum
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ortools.sat.python import cp_model

from common.grid import print_banner


class PuzzleVersion(Enum):
    FIVE_BY_FIVE = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class StitchesPuzzle:
    """Stitches puzzle: `col_clues`, `row_clues`, `areas` (H x W block IDs), `stitches_per_pair`."""

    def __init__(self, col_clues, row_clues, areas, stitches_per_pair=1):
        self.col_clues = list(col_clues)
        self.row_clues = list(row_clues)
        self.areas = areas
        self.stitches_per_pair = stitches_per_pair
        self.width = len(self.col_clues)
        self.height = len(self.row_clues)

    @classmethod
    def from_task(cls, task, width, height, stitches_per_pair=1):
        p0, p1 = task.strip().split(";")
        clues = [int(x) for x in p0.split("_")]
        col_clues = clues[:width]
        row_clues = clues[width : width + height]
        area_vals = [int(x) for x in p1.split(",")]
        if len(area_vals) != width * height:
            raise ValueError(f"Expected {width * height} area IDs, got {len(area_vals)}")
        areas = [area_vals[r * width : (r + 1) * width] for r in range(height)]
        return cls(col_clues, row_clues, areas, stitches_per_pair=stitches_per_pair)

    def pretty_print(self):
        print("Col clues:", self.col_clues)
        print("Row clues:", self.row_clues)
        for row in self.areas:
            print(" ".join(f"{v:>2}" for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE:
        return StitchesPuzzle.from_task(
            "4_4_2_3_1_2_1_4_3_4;1,2,2,2,3,1,3,3,2,3,1,3,3,3,3,1,4,4,4,4,1,5,5,5,4",
            width=5,
            height=5,
            stitches_per_pair=1,
        )
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Stitches using OR-Tools CP-SAT. Returns `{"h": set, "v": set}`."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()

    h = {}
    v = {}
    pair_edges = {}

    for r in range(H):
        for c in range(W):
            b1 = puzzle.areas[r][c]
            if c + 1 < W:
                b2 = puzzle.areas[r][c + 1]
                if b1 != b2:
                    var = model.new_bool_var(f"h_{r}_{c}")
                    h[(r, c)] = var
                    pair = (min(b1, b2), max(b1, b2))
                    pair_edges.setdefault(pair, []).append(var)
            if r + 1 < H:
                b2 = puzzle.areas[r + 1][c]
                if b1 != b2:
                    var = model.new_bool_var(f"v_{r}_{c}")
                    v[(r, c)] = var
                    pair = (min(b1, b2), max(b1, b2))
                    pair_edges.setdefault(pair, []).append(var)

    # At most 1 stitch per cell hole
    deg = {}
    for r in range(H):
        for c in range(W):
            inc = []
            if (r, c - 1) in h:
                inc.append(h[(r, c - 1)])
            if (r, c) in h:
                inc.append(h[(r, c)])
            if (r - 1, c) in v:
                inc.append(v[(r - 1, c)])
            if (r, c) in v:
                inc.append(v[(r, c)])
            d = model.new_bool_var(f"deg_{r}_{c}")
            model.add(sum(inc) == d)
            deg[(r, c)] = d

    # Row & column hole counts
    for r, target in enumerate(puzzle.row_clues):
        model.add(sum(deg[(r, c)] for c in range(W)) == target)
    for c, target in enumerate(puzzle.col_clues):
        model.add(sum(deg[(r, c)] for r in range(H)) == target)

    # Exact stitches per adjacent block pair
    for edges in pair_edges.values():
        model.add(sum(edges) == puzzle.stitches_per_pair)

    solver = cp_model.CpSolver()
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    return {
        "h": {coord for coord, var in h.items() if solver.value(var) == 1},
        "v": {coord for coord, var in v.items() if solver.value(var) == 1},
    }


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
    print_banner("Attempting to solve 5x5 Stitches")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        print(f"Horizontal stitches: {len(sol['h'])}, Vertical stitches: {len(sol['v'])}")


if __name__ == "__main__":
    main()
