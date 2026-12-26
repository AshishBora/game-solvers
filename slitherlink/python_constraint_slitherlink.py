"""Slitherlink (Loop) puzzle solver using OR-Tools CP-SAT (`add_circuit`)."""

from enum import Enum
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ortools.sat.python import cp_model

from common.cpsat import solve_cp_model
from common.grid import print_banner
from common.puzzle_loop import decode_rle_cells


class PuzzleVersion(Enum):
    FIVE_BY_FIVE = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class SlitherlinkPuzzle:
    """Slitherlink puzzle: `width`, `height`, and `clues[r][c]` (`-1` = none, `0..3`)."""

    def __init__(self, width, height, clues):
        self.width = width
        self.height = height
        self.clues = [list(row) for row in clues]

    @classmethod
    def from_task(cls, task, width, height):
        flat = decode_rle_cells(task.strip(), blank_val=-1)
        if len(flat) < width * height:
            flat.extend([-1] * (width * height - len(flat)))
        if len(flat) != width * height:
            raise ValueError(f"Expected {width * height} cells, got {len(flat)}")
        clues = [flat[r * width : (r + 1) * width] for r in range(height)]
        return cls(width, height, clues)

    def pretty_print(self):
        for row in self.clues:
            print(" ".join(str(v) if v >= 0 else "." for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE:
        return SlitherlinkPuzzle.from_task("a2f22a23222a1220d", width=5, height=5)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Slitherlink using OR-Tools CP-SAT `add_circuit`.

    Returns `{"h": set of (r, c), "v": set of (r, c)}` of active horizontal and vertical edges.
    """
    H, W = puzzle.height, puzzle.width
    VH, VW = H + 1, W + 1
    model = cp_model.CpModel()

    def vid(r, c):
        return r * VW + c

    h = {(r, c): model.new_bool_var(f"h_{r}_{c}") for r in range(VH) for c in range(W)}
    v = {(r, c): model.new_bool_var(f"v_{r}_{c}") for r in range(H) for c in range(VW)}

    # Clue constraints
    for r in range(H):
        for c in range(W):
            clue = puzzle.clues[r][c]
            if clue >= 0:
                model.add(h[(r, c)] + h[(r + 1, c)] + v[(r, c)] + v[(r, c + 1)] == clue)

    # Single closed loop via add_circuit on vertex graph
    arcs = []
    for r in range(VH):
        for c in range(VW):
            u = vid(r, c)
            self_loop = model.new_bool_var(f"sl_{r}_{c}")
            arcs.append((u, u, self_loop))

    for r in range(VH):
        for c in range(W):
            u, w = vid(r, c), vid(r, c + 1)
            a1 = model.new_bool_var(f"ah1_{r}_{c}")
            a2 = model.new_bool_var(f"ah2_{r}_{c}")
            model.add(h[(r, c)] == a1 + a2)
            arcs.append((u, w, a1))
            arcs.append((w, u, a2))

    for r in range(H):
        for c in range(VW):
            u, w = vid(r, c), vid(r + 1, c)
            a1 = model.new_bool_var(f"av1_{r}_{c}")
            a2 = model.new_bool_var(f"av2_{r}_{c}")
            model.add(v[(r, c)] == a1 + a2)
            arcs.append((u, w, a1))
            arcs.append((w, u, a2))

    model.add_circuit(arcs)
    model.add(sum(h.values()) + sum(v.values()) >= 4)

    var_map = {("h", r, c): var for (r, c), var in h.items()}
    var_map.update({("v", r, c): var for (r, c), var in v.items()})
    raw = solve_cp_model(model, var_map)
    if raw is None:
        return None
    return {
        "h": {(r, c) for (t, r, c), val in raw.items() if t == "h" and val == 1},
        "v": {(r, c) for (t, r, c), val in raw.items() if t == "v" and val == 1},
    }


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
    print_banner("Attempting to solve 5x5 Slitherlink")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        print(f"Found {len(sol['h'])} horizontal + {len(sol['v'])} vertical edges")


if __name__ == "__main__":
    main()
