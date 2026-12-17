"""Binairo+ puzzle solver using OR-Tools CP-SAT."""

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


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class BinairoPlusPuzzle:
    """Binairo+ puzzle: grid (`-1`=empty, `0`=white, `1`=black) + `eq`/`ne` edge constraints."""

    def __init__(self, grid, eq_edges, ne_edges):
        self.grid = grid
        self.eq_edges = eq_edges  # list of ((r1, c1), (r2, c2))
        self.ne_edges = ne_edges  # list of ((r1, c1), (r2, c2))
        self.height = len(grid)
        self.width = len(grid[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height):
        """Decode puzzle-binairo.com Binairo+ `task` string (`cells|signs`)."""
        parts = task.split("|")
        cells = decode_rle_cells(parts[0], blank_val=-1)
        if len(cells) != width * height:
            raise ValueError(f"Expected {width * height} cells, got {len(cells)}")
        grid = [cells[r * width : (r + 1) * width] for r in range(height)]

        eq_edges = []
        ne_edges = []
        if len(parts) > 1 and parts[1]:
            signs = decode_rle_cells(parts[1], blank_val=0)
            signs.extend([0] * (width * height - len(signs)))
            for idx, val in enumerate(signs):
                r, c = idx // width, idx % width
                right = val % 3
                down = val // 3
                if right == 1 and c + 1 < width:
                    eq_edges.append(((r, c), (r, c + 1)))
                elif right == 2 and c + 1 < width:
                    ne_edges.append(((r, c), (r, c + 1)))
                if down == 1 and r + 1 < height:
                    eq_edges.append(((r, c), (r + 1, c)))
                elif down == 2 and r + 1 < height:
                    ne_edges.append(((r, c), (r + 1, c)))

        return cls(grid, eq_edges, ne_edges)

    def pretty_print(self):
        symbols = {-1: ".", 0: "O", 1: "#"}
        for row in self.grid:
            print(" ".join(symbols[v] for v in row))


def get_puzzle(puzzle_version):
    """Return a sample BinairoPlusPuzzle for the given `PuzzleVersion`."""
    if puzzle_version == PuzzleVersion.SIX_BY_SIX:
        return BinairoPlusPuzzle.from_task("g1a0c1a1d0a0c1a1g|a1h3h6m1b", width=6, height=6)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Binairo+ using OR-Tools CP-SAT."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    for r in range(H):
        for c in range(W):
            val = puzzle.grid[r][c]
            if val in (0, 1):
                model.add(x[get_cell_id(r, c)] == val)

    for r in range(H):
        model.add(sum(x[get_cell_id(r, c)] for c in range(W)) == W // 2)
    for c in range(W):
        model.add(sum(x[get_cell_id(r, c)] for r in range(H)) == H // 2)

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

    for (r1, c1), (r2, c2) in puzzle.eq_edges:
        model.add(x[get_cell_id(r1, c1)] == x[get_cell_id(r2, c2)])
    for (r1, c1), (r2, c2) in puzzle.ne_edges:
        model.add(x[get_cell_id(r1, c1)] != x[get_cell_id(r2, c2)])

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    """Solve `puzzle` using the requested `SolverVersion`."""
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
    print_banner("Attempting to solve 6x6 Binairo+")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join(str(sol[get_cell_id(r, c)]) for c in range(puzzle.width)))


if __name__ == "__main__":
    main()