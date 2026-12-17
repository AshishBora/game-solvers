"""Lollipops puzzle solver using OR-Tools CP-SAT."""

from enum import Enum
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ortools.sat.python import cp_model

from common.grid import get_cell_id, print_banner
from common.puzzle_loop import decode_rle_cells


class PuzzleVersion(Enum):
    SIX_BY_SIX = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class LollipopsPuzzle:
    """Lollipops puzzle: 0=empty, 1=circle, 2=horizontal stick, 3=vertical stick."""

    def __init__(self, grid):
        self.grid = grid
        self.height = len(grid)
        self.width = len(grid[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height):
        cells = decode_rle_cells(task, blank_val=0)
        if len(cells) != width * height:
            raise ValueError(f"Expected {width * height} cells, got {len(cells)}")
        return cls([cells[r * width : (r + 1) * width] for r in range(height)])

    def pretty_print(self):
        sym = {0: ".", 1: "O", 2: "-", 3: "|"}
        for row in self.grid:
            print(" ".join(sym[v] for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.SIX_BY_SIX:
        return LollipopsPuzzle.from_task("b3b3f2b13i1a2a1e", width=6, height=6)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Lollipops using OR-Tools CP-SAT. Returns `{cid: 0|1|2|3}`."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()

    s = {}
    nonempty = {}
    for r in range(H):
        for c in range(W):
            sv = [model.new_bool_var(f"s_{r}_{c}_{k}") for k in range(4)]
            model.add(sum(sv) == 1)
            s[(r, c)] = sv
            nonempty[(r, c)] = 1 - sv[0]
            if puzzle.grid[r][c] in (1, 2, 3):
                model.add(sv[puzzle.grid[r][c]] == 1)

    # 1. Every non-empty cell belongs to a valid 2-cell lollipop, isolated from others
    for r in range(H):
        for c in range(W):
            # Circle (1): exact 1 matching stick neighbor, 0 other non-empty neighbors
            match_sticks = []
            for dc in (-1, 1):
                if 0 <= c + dc < W:
                    match_sticks.append(s[(r, c + dc)][3])
            for dr in (-1, 1):
                if 0 <= r + dr < H:
                    match_sticks.append(s[(r + dr, c)][2])
            all_nbrs = [
                nonempty[(r + dr, c + dc)]
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
                if 0 <= r + dr < H and 0 <= c + dc < W
            ]
            model.add(sum(match_sticks) == 1).only_enforce_if(s[(r, c)][1])
            model.add(sum(all_nbrs) == 1).only_enforce_if(s[(r, c)][1])

            # Vertical stick (2): exact 1 vertical circle neighbor, 0 other non-empty
            v_circles = [s[(r + dr, c)][1] for dr in (-1, 1) if 0 <= r + dr < H]
            model.add(sum(v_circles) == 1).only_enforce_if(s[(r, c)][2])
            model.add(sum(all_nbrs) == 1).only_enforce_if(s[(r, c)][2])

            # Horizontal stick (3): exact 1 horizontal circle neighbor, 0 other non-empty
            h_circles = [s[(r, c + dc)][1] for dc in (-1, 1) if 0 <= c + dc < W]
            model.add(sum(h_circles) == 1).only_enforce_if(s[(r, c)][3])
            model.add(sum(all_nbrs) == 1).only_enforce_if(s[(r, c)][3])

    # 2. Same-type parts in a row or column must be separated by a different part
    for t in (1, 2, 3):
        other = {
            (r, c): sum(s[(r, c)][tp] for tp in (1, 2, 3) if tp != t)
            for r in range(H)
            for c in range(W)
        }
        for r in range(H):
            for c1 in range(W):
                for c2 in range(c1 + 1, W):
                    between = sum(other[(r, c)] for c in range(c1 + 1, c2))
                    model.add(s[(r, c1)][t] + s[(r, c2)][t] - between <= 1)
        for c in range(W):
            for r1 in range(H):
                for r2 in range(r1 + 1, H):
                    between = sum(other[(r, c)] for r in range(r1 + 1, r2))
                    model.add(s[(r1, c)][t] + s[(r2, c)][t] - between <= 1)

    solver = cp_model.CpSolver()
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    res = {}
    for r in range(H):
        for c in range(W):
            for k in range(4):
                if solver.value(s[(r, c)][k]) == 1:
                    res[get_cell_id(r, c)] = k
                    break
    return res


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
    print_banner("Attempting to solve 6x6 Lollipops")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        sym = {0: ".", 1: "O", 2: "-", 3: "|"}
        for r in range(puzzle.height):
            print(" ".join(sym[sol[get_cell_id(r, c)]] for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
