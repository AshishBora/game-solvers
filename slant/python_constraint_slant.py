"""Slant puzzle solver using OR-Tools CP-SAT."""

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
    FIVE_BY_FIVE = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class SlantPuzzle:
    """Slant puzzle on an `H x W` cell grid with `(H+1) x (W+1)` vertex clues (-1=none, 0..4)."""

    def __init__(self, clues, width, height):
        self.clues = clues
        self.width = width
        self.height = height

    @classmethod
    def from_task(cls, task, width, height):
        vals = decode_rle_cells(task, blank_val=-1)
        vw, vh = width + 1, height + 1
        if len(vals) != vw * vh:
            raise ValueError(f"Expected {vw * vh} vertex clues, got {len(vals)}")
        return cls([vals[r * vw : (r + 1) * vw] for r in range(vh)], width, height)

    def pretty_print(self):
        for row in self.clues:
            print(" ".join("." if v < 0 else str(v) for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE:
        return SlantPuzzle.from_task("11a10a1b1a112f14b22b3c1c", width=5, height=5)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Slant using OR-Tools CP-SAT.

    Returns `{cid: 0|1}` per cell: 0 = `\\` (joins top-left to bottom-right vertices),
    1 = `/` (joins top-right to bottom-left vertices).
    """
    H, W = puzzle.height, puzzle.width
    VH, VW = H + 1, W + 1
    model = cp_model.CpModel()
    s = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    # Diagonals incident to each vertex: list of (cell_var_literal, neighbor_vertex)
    incident = {(vr, vc): [] for vr in range(VH) for vc in range(VW)}
    for r in range(H):
        for c in range(W):
            back = s[get_cell_id(r, c)].negated()  # `\`
            fwd = s[get_cell_id(r, c)]  # `/`
            incident[(r, c)].append((back, (r + 1, c + 1)))
            incident[(r + 1, c + 1)].append((back, (r, c)))
            incident[(r, c + 1)].append((fwd, (r + 1, c)))
            incident[(r + 1, c)].append((fwd, (r, c + 1)))

    # 1. Vertex clues
    for vr in range(VH):
        for vc in range(VW):
            clue = puzzle.clues[vr][vc]
            if clue >= 0:
                model.add(sum(lit for lit, _ in incident[(vr, vc)]) == clue)

    # 2. No loops: every vertex must reach the border through diagonals (levels strictly decrease)
    n_levels = VH * VW
    level = {
        v: model.new_int_var(0, n_levels, f"lvl_{v[0]}_{v[1]}")
        for v in incident
    }
    for (vr, vc), v_level in level.items():
        if vr in (0, VH - 1) or vc in (0, VW - 1):
            model.add(v_level == 0)
            continue
        closers = []
        for lit, nbr in incident[(vr, vc)]:
            closer = model.new_bool_var(f"cl_{vr}_{vc}_{nbr[0]}_{nbr[1]}")
            model.add_implication(closer, lit)
            model.add(level[nbr] + 1 <= v_level).only_enforce_if(closer)
            closers.append(closer)
        model.add(sum(closers) >= 1)

    return solve_cp_model(model, s)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
    print_banner("Attempting to solve 5x5 Slant")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print("".join("/" if sol[get_cell_id(r, c)] == 1 else "\\" for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
