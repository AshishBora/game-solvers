"""Masyu (Pearl) puzzle solver using OR-Tools CP-SAT."""

from enum import Enum
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ortools.sat.python import cp_model

from common.grid import print_banner
from common.puzzle_loop import decode_rle_cells


class PuzzleVersion(Enum):
    SIX_BY_SIX = 1
    EIGHT_BY_EIGHT = 2


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT (add_circuit)


class MasyuPuzzle:
    """Masyu puzzle on an `H x W` grid: 0=empty, 1=white circle, 2=black circle."""

    def __init__(self, grid):
        self.grid = grid
        self.height = len(grid)
        self.width = len(grid[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height):
        """Decode puzzle-masyu.com `task` string (`W`, `B`, `a..z` blanks)."""
        cells = decode_rle_cells(task, blank_val=0, extra_map={"W": 1, "B": 2})
        if len(cells) != width * height:
            raise ValueError(f"Expected {width * height} cells, got {len(cells)}")
        grid = [cells[r * width : (r + 1) * width] for r in range(height)]
        return cls(grid)

    def pretty_print(self):
        symbols = {0: ".", 1: "W", 2: "B"}
        for row in self.grid:
            print(" ".join(symbols[v] for v in row))


def get_puzzle(puzzle_version):
    """Return a sample MasyuPuzzle for the given `PuzzleVersion`."""
    if puzzle_version == PuzzleVersion.SIX_BY_SIX:
        return MasyuPuzzle.from_task("BWdWaWaWWWaBWcWaWdWbWf", width=6, height=6)
    if puzzle_version == PuzzleVersion.EIGHT_BY_EIGHT:
        return MasyuPuzzle.from_task(
            "eWWaWaWWWiWBBWbWWBWfWcBaWcWcWWcWbBbB",
            width=8,
            height=8,
        )
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Masyu using OR-Tools CP-SAT with `add_circuit` single-loop constraint.

    Returns `{"h": set_of_(r,c), "v": set_of_(r,c)}` or `None` if infeasible.
    """
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()

    h = {(r, c): model.new_bool_var(f"h_{r}_{c}") for r in range(H) for c in range(W - 1)}
    v = {(r, c): model.new_bool_var(f"v_{r}_{c}") for r in range(H - 1) for c in range(W)}
    active = {(r, c): model.new_bool_var(f"a_{r}_{c}") for r in range(H) for c in range(W)}

    # Degree 0 or 2 at every cell, and circles must be visited.
    for r in range(H):
        for c in range(W):
            inc = []
            if c > 0:
                inc.append(h[r, c - 1])
            if c < W - 1:
                inc.append(h[r, c])
            if r > 0:
                inc.append(v[r - 1, c])
            if r < H - 1:
                inc.append(v[r, c])
            model.add(sum(inc) == 2 * active[r, c])

            cell = puzzle.grid[r][c]
            if cell != 0:
                model.add(active[r, c] == 1)

            if cell == 1:  # White circle: straight through, turn at >= 1 neighbor
                go_h = model.new_bool_var(f"wh_{r}_{c}")
                go_v = model.new_bool_var(f"wv_{r}_{c}")
                model.add(go_h + go_v == 1)

                if 0 < c < W - 1:
                    model.add(h[r, c - 1] == 1).only_enforce_if(go_h)
                    model.add(h[r, c] == 1).only_enforce_if(go_h)
                    if c - 1 > 0 and c + 1 < W - 1:
                        model.add(h[r, c - 2] + h[r, c + 1] <= 1).only_enforce_if(go_h)
                else:
                    model.add(go_h == 0)

                if 0 < r < H - 1:
                    model.add(v[r - 1, c] == 1).only_enforce_if(go_v)
                    model.add(v[r, c] == 1).only_enforce_if(go_v)
                    if r - 1 > 0 and r + 1 < H - 1:
                        model.add(v[r - 2, c] + v[r + 1, c] <= 1).only_enforce_if(go_v)
                else:
                    model.add(go_v == 0)

            elif cell == 2:  # Black circle: turn here, go straight through both neighbors
                h_edges = ([h[r, c - 1]] if c > 0 else []) + ([h[r, c]] if c < W - 1 else [])
                v_edges = ([v[r - 1, c]] if r > 0 else []) + ([v[r, c]] if r < H - 1 else [])
                model.add(sum(h_edges) == 1)
                model.add(sum(v_edges) == 1)

                if c > 0:
                    if c >= 2:
                        model.add_implication(h[r, c - 1], h[r, c - 2])
                    else:
                        model.add(h[r, c - 1] == 0)
                if c < W - 1:
                    if c + 2 < W:
                        model.add_implication(h[r, c], h[r, c + 1])
                    else:
                        model.add(h[r, c] == 0)
                if r > 0:
                    if r >= 2:
                        model.add_implication(v[r - 1, c], v[r - 2, c])
                    else:
                        model.add(v[r - 1, c] == 0)
                if r < H - 1:
                    if r + 2 < H:
                        model.add_implication(v[r, c], v[r + 1, c])
                    else:
                        model.add(v[r, c] == 0)

    # Single-loop constraint via add_circuit
    arcs = []
    for r in range(H):
        for c in range(W):
            u = r * W + c
            arcs.append((u, u, active[r, c].negated()))

    for (r, c), var in h.items():
        u = r * W + c
        w = r * W + (c + 1)
        d_uw = model.new_bool_var(f"dh_{r}_{c}_f")
        d_wu = model.new_bool_var(f"dh_{r}_{c}_b")
        model.add(d_uw + d_wu == var)
        arcs.append((u, w, d_uw))
        arcs.append((w, u, d_wu))

    for (r, c), var in v.items():
        u = r * W + c
        w = (r + 1) * W + c
        d_uw = model.new_bool_var(f"dv_{r}_{c}_f")
        d_wu = model.new_bool_var(f"dv_{r}_{c}_b")
        model.add(d_uw + d_wu == var)
        arcs.append((u, w, d_uw))
        arcs.append((w, u, d_wu))

    model.add_circuit(arcs)

    solver = cp_model.CpSolver()
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None

    return {
        "h": {coord for coord, var in h.items() if solver.value(var) == 1},
        "v": {coord for coord, var in v.items() if solver.value(var) == 1},
    }


def solve(puzzle, solver_version=SolverVersion.V1):
    """Solve `puzzle` using the requested `SolverVersion`."""
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
    print_banner("Attempting to solve 6x6 Masyu")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is None:
        print("No solution found.")
    else:
        print(f"Horizontal edges: {len(sol['h'])}, Vertical edges: {len(sol['v'])}")


if __name__ == "__main__":
    main()