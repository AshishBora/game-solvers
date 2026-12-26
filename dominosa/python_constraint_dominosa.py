"""Dominosa puzzle solver using OR-Tools CP-SAT."""

from collections import defaultdict
from enum import Enum
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ortools.sat.python import cp_model

from common.cpsat import solve_cp_model
from common.grid import print_banner


class PuzzleVersion(Enum):
    FOUR_BY_FOUR = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class DominosaPuzzle:
    """Dominosa puzzle: `max_pip`, `rows = max_pip + 1`, `cols = max_pip + 2`, `grid[r][c]`."""

    def __init__(self, max_pip, grid):
        self.max_pip = max_pip
        self.height = len(grid)
        self.width = len(grid[0])
        self.grid = [list(row) for row in grid]

    @classmethod
    def from_task(cls, task, width=None, height=None):
        nums = [int(a or b) for a, b in re.findall(r"\[(\d+)\]|(\d)", task.strip())]
        max_pip = max(nums)
        rows = max_pip + 1
        cols = max_pip + 2
        if len(nums) != rows * cols:
            raise ValueError(f"Expected {rows * cols} cells for max_pip={max_pip}, got {len(nums)}")
        grid = [nums[r * cols : (r + 1) * cols] for r in range(rows)]
        return cls(max_pip, grid)

    def pretty_print(self):
        for row in self.grid:
            print(" ".join(f"{v:2d}" for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FOUR_BY_FOUR:
        return DominosaPuzzle.from_task("210002243341420321113312304440")
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Dominosa using OR-Tools CP-SAT. Returns list of `((r1, c1), (r2, c2))` dominoes."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()

    edges = []
    incident = defaultdict(list)
    by_pair = defaultdict(list)

    for r in range(H):
        for c in range(W):
            if c + 1 < W:
                e = ((r, c), (r, c + 1))
                v = model.new_bool_var(f"h_{r}_{c}")
                edges.append((e, v))
                incident[(r, c)].append(v)
                incident[(r, c + 1)].append(v)
                p, q = puzzle.grid[r][c], puzzle.grid[r][c + 1]
                by_pair[(min(p, q), max(p, q))].append(v)
            if r + 1 < H:
                e = ((r, c), (r + 1, c))
                v = model.new_bool_var(f"v_{r}_{c}")
                edges.append((e, v))
                incident[(r, c)].append(v)
                incident[(r + 1, c)].append(v)
                p, q = puzzle.grid[r][c], puzzle.grid[r + 1][c]
                by_pair[(min(p, q), max(p, q))].append(v)

    for r in range(H):
        for c in range(W):
            model.add(sum(incident[(r, c)]) == 1)

    for p in range(puzzle.max_pip + 1):
        for q in range(p, puzzle.max_pip + 1):
            model.add(sum(by_pair[(p, q)]) == 1)

    var_map = {i: v for i, (_, v) in enumerate(edges)}
    raw = solve_cp_model(model, var_map)
    if raw is None:
        return None
    return [e for i, (e, _) in enumerate(edges) if raw[i] == 1]


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FOUR_BY_FOUR)
    print_banner("Attempting to solve 4x4 Dominosa")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        print(f"Found {len(sol)} dominoes: {sol[:5]} ...")


if __name__ == "__main__":
    main()
