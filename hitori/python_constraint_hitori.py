"""Hitori puzzle solver using OR-Tools CP-SAT."""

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


def _decode_hitori_task(task, width, height):
    """Decode `task` (`1..9`, `a..z` -> 10..35) into an `H x W` integer grid."""
    task = task.strip()
    if len(task) != width * height:
        raise ValueError(f"Expected {width * height} chars, got {len(task)}")
    vals = []
    for ch in task:
        if "1" <= ch <= "9":
            vals.append(int(ch))
        elif "a" <= ch <= "z":
            vals.append(ord(ch) - ord("a") + 10)
        else:
            raise ValueError(f"Unknown task char: {ch!r}")
    return [vals[r * width : (r + 1) * width] for r in range(height)]


class HitoriPuzzle:
    """Hitori puzzle on an `H x W` grid of integers."""

    def __init__(self, grid):
        self.grid = grid
        self.height = len(grid)
        self.width = len(grid[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height):
        return cls(_decode_hitori_task(task, width, height))

    def pretty_print(self):
        for row in self.grid:
            print(" ".join(f"{v:>2}" for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE:
        return HitoriPuzzle.from_task("1142414332442315354452343", width=5, height=5)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Hitori using OR-Tools CP-SAT. Returns `{cid: 0|1}` (1=shaded)."""
    H, W = puzzle.height, puzzle.width
    N = H * W
    model = cp_model.CpModel()

    x = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }
    w = {(r, c): 1 - x[get_cell_id(r, c)] for r in range(H) for c in range(W)}

    # 1. No duplicate unshaded numbers in any row or column
    for r in range(H):
        by_val = {}
        for c in range(W):
            by_val.setdefault(puzzle.grid[r][c], []).append(c)
        for cols in by_val.values():
            if len(cols) > 1:
                model.add(sum(w[(r, c)] for c in cols) <= 1)

    for c in range(W):
        by_val = {}
        for r in range(H):
            by_val.setdefault(puzzle.grid[r][c], []).append(r)
        for rows in by_val.values():
            if len(rows) > 1:
                model.add(sum(w[(r, c)] for r in rows) <= 1)

    # 2. No two shaded cells orthogonally adjacent
    for r in range(H):
        for c in range(W):
            if c + 1 < W:
                model.add(x[get_cell_id(r, c)] + x[get_cell_id(r, c + 1)] <= 1)
            if r + 1 < H:
                model.add(x[get_cell_id(r, c)] + x[get_cell_id(r + 1, c)] <= 1)

    # 3. Single connected component of unshaded cells (flow from (0,0) if unshaded, else (0,1))
    flow = {}
    for r in range(H):
        for c in range(W):
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < H and 0 <= nc < W:
                    fv = model.new_int_var(0, N, f"f_{r}_{c}_{nr}_{nc}")
                    model.add(fv <= N * w[(r, c)])
                    model.add(fv <= N * w[(nr, nc)])
                    flow[(r, c, nr, nc)] = fv

    for r in range(H):
        for c in range(W):
            inflow = sum(
                flow[(nr, nc, r, c)]
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
                for nr, nc in ((r + dr, c + dc),)
                if (nr, nc, r, c) in flow
            )
            outflow = sum(
                flow[(r, c, nr, nc)]
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
                for nr, nc in ((r + dr, c + dc),)
                if (r, c, nr, nc) in flow
            )
            if (r, c) == (0, 0):
                model.add(inflow - outflow == w[(0, 0)]).only_enforce_if(x[get_cell_id(0, 0)])
            elif (r, c) == (0, 1):
                model.add(inflow - outflow == w[(0, 1)]).only_enforce_if(
                    x[get_cell_id(0, 0)].negated()
                )
            else:
                model.add(inflow - outflow == w[(r, c)])

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
    print_banner("Attempting to solve 5x5 Hitori")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(
                " ".join(
                    "#" if sol[get_cell_id(r, c)] == 1 else str(puzzle.grid[r][c])
                    for c in range(puzzle.width)
                )
            )


if __name__ == "__main__":
    main()
