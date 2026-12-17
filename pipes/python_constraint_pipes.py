"""Pipes (Net) puzzle solver using OR-Tools CP-SAT."""

from enum import Enum
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ortools.sat.python import cp_model

from common.grid import get_cell_id, print_banner

RIGHT, UP, LEFT, DOWN = 1, 2, 4, 8


class PuzzleVersion(Enum):
    FOUR_BY_FOUR = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


def _rotate_shl(mask, k):
    """Apply `shlr4(mask, k)` (CCW by `k` in R=1, U=2, L=4, D=8)."""
    for _ in range(k % 4):
        mask = ((mask << 1) | (mask >> 3)) & 15
    return mask


class PipesPuzzle:
    """Pipes puzzle on an `H x W` grid of 4-bit (U=1, R=2, D=4, L=8) tile masks."""

    def __init__(self, masks):
        self.masks = masks
        self.height = len(masks)
        self.width = len(masks[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height):
        task = task.strip()
        if len(task) != width * height:
            raise ValueError(f"Expected {width * height} hex chars, got {len(task)}")
        masks = [
            [int(task[r * width + c], 16) for c in range(width)]
            for r in range(height)
        ]
        return cls(masks)

    def pretty_print(self):
        for row in self.masks:
            print(" ".join(f"{m:x}" for m in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FOUR_BY_FOUR:
        return PipesPuzzle.from_task("291367b326ec4b24", width=4, height=4)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Pipes using OR-Tools CP-SAT. Returns `{cid: cw_rotations (0..3)}`."""
    H, W = puzzle.height, puzzle.width
    N = H * W
    model = cp_model.CpModel()

    is_rot = {}
    has_dir = {}
    for r in range(H):
        for c in range(W):
            m = puzzle.masks[r][c]
            r_vars = [model.new_bool_var(f"rot_{r}_{c}_{k}") for k in range(4)]
            model.add(sum(r_vars) == 1)
            for k in range(4):
                is_rot[(r, c, k)] = r_vars[k]
            for d in (UP, RIGHT, DOWN, LEFT):
                has_dir[(r, c, d)] = sum(r_vars[k] for k in range(4) if _rotate_shl(m, k) & d)

    # No pipes pointing outside the board
    for c in range(W):
        model.add(has_dir[(0, c, UP)] == 0)
        model.add(has_dir[(H - 1, c, DOWN)] == 0)
    for r in range(H):
        model.add(has_dir[(r, 0, LEFT)] == 0)
        model.add(has_dir[(r, W - 1, RIGHT)] == 0)

    # Matching adjacent pipes + spanning tree flow
    h_edge = {}
    v_edge = {}
    for r in range(H):
        for c in range(W):
            if c + 1 < W:
                model.add(has_dir[(r, c, RIGHT)] == has_dir[(r, c + 1, LEFT)])
                e = model.new_bool_var(f"he_{r}_{c}")
                model.add(e == has_dir[(r, c, RIGHT)])
                h_edge[(r, c)] = e
            if r + 1 < H:
                model.add(has_dir[(r, c, DOWN)] == has_dir[(r + 1, c, UP)])
                e = model.new_bool_var(f"ve_{r}_{c}")
                model.add(e == has_dir[(r, c, DOWN)])
                v_edge[(r, c)] = e

    # Tree condition: N - 1 edges + connected from (0, 0)
    model.add(sum(h_edge.values()) + sum(v_edge.values()) == N - 1)

    flow = {}
    for r in range(H):
        for c in range(W):
            if c + 1 < W:
                e = h_edge[(r, c)]
                f1 = model.new_int_var(0, N, f"fh1_{r}_{c}")
                f2 = model.new_int_var(0, N, f"fh2_{r}_{c}")
                model.add(f1 <= N * e)
                model.add(f2 <= N * e)
                flow[(r, c, r, c + 1)] = f1
                flow[(r, c + 1, r, c)] = f2
            if r + 1 < H:
                e = v_edge[(r, c)]
                f1 = model.new_int_var(0, N, f"fv1_{r}_{c}")
                f2 = model.new_int_var(0, N, f"fv2_{r}_{c}")
                model.add(f1 <= N * e)
                model.add(f2 <= N * e)
                flow[(r, c, r + 1, c)] = f1
                flow[(r + 1, c, r, c)] = f2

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
                model.add(outflow - inflow == N - 1)
            else:
                model.add(inflow - outflow == 1)

    solver = cp_model.CpSolver()
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None

    res = {}
    for r in range(H):
        for c in range(W):
            for k in range(4):
                if solver.value(is_rot[(r, c, k)]) == 1:
                    res[get_cell_id(r, c)] = k
                    break
    return res


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FOUR_BY_FOUR)
    print_banner("Attempting to solve 4x4 Pipes")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join(str(sol[get_cell_id(r, c)]) for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
