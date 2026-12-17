"""Shingoki puzzle solver using OR-Tools CP-SAT."""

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
    V1 = 1  # OR-Tools CP-SAT (add_circuit)


def _decode_shingoki_task(task, width, height):
    """Decode `task` into `(H+1) x (W+1)` vertex grid: 0=none, >0=white(k), <0=black(|k|)."""
    VH, VW = height + 1, width + 1
    cells = []
    i = 0
    while i < len(task):
        ch = task[i]
        if "a" <= ch <= "z":
            cells.extend([0] * (ord(ch) - ord("a") + 1))
            i += 1
        elif ch in ("W", "B"):
            i += 1
            j = i
            while j < len(task) and task[j].isdigit():
                j += 1
            val = int(task[i:j])
            cells.append(val if ch == "W" else -val)
            i = j
        else:
            raise ValueError(f"Unknown task char {ch!r} at {i}")
    if len(cells) != VH * VW:
        raise ValueError(f"Expected {VH * VW} vertices, got {len(cells)}")
    return [cells[r * VW : (r + 1) * VW] for r in range(VH)]


class ShingokiPuzzle:
    """Shingoki puzzle on a `H x W` square grid (`(H+1)x(W+1)` lattice vertices)."""

    def __init__(self, vertices, width, height):
        self.vertices = vertices
        self.width = width
        self.height = height
        self.vh = height + 1
        self.vw = width + 1

    @classmethod
    def from_task(cls, task, width, height):
        return cls(_decode_shingoki_task(task, width, height), width, height)

    def pretty_print(self):
        for row in self.vertices:
            print(" ".join(f"W{v}" if v > 0 else (f"B{-v}" if v < 0 else " .") for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE:
        return ShingokiPuzzle.from_task("dB5bB6W2hB2bB2fB2B2dW2b", width=5, height=5)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def _straight_len_expr(model, edge_vars, prefix_name):
    """Return CP-SAT linear expression for consecutive leading 1s in `edge_vars`."""
    if not edge_vars:
        return 0
    reaches = []
    for t, evar in enumerate(edge_vars):
        rvar = model.new_bool_var(f"{prefix_name}_{t}")
        if t == 0:
            model.add(rvar == evar)
        else:
            prev = reaches[-1]
            model.add(rvar <= evar)
            model.add(rvar <= prev)
            model.add(rvar >= evar + prev - 1)
        reaches.append(rvar)
    return sum(reaches)


def solve_cpsat(puzzle):
    """Solve Shingoki using OR-Tools CP-SAT with `add_circuit`."""
    VH, VW = puzzle.vh, puzzle.vw
    model = cp_model.CpModel()

    h = {(r, c): model.new_bool_var(f"h_{r}_{c}") for r in range(VH) for c in range(VW - 1)}
    v = {(r, c): model.new_bool_var(f"v_{r}_{c}") for r in range(VH - 1) for c in range(VW)}
    active = {(r, c): model.new_bool_var(f"a_{r}_{c}") for r in range(VH) for c in range(VW)}

    for r in range(VH):
        for c in range(VW):
            inc = []
            if c > 0:
                inc.append(h[r, c - 1])
            if c < VW - 1:
                inc.append(h[r, c])
            if r > 0:
                inc.append(v[r - 1, c])
            if r < VH - 1:
                inc.append(v[r, c])
            model.add(sum(inc) == 2 * active[r, c])

            clue = puzzle.vertices[r][c]
            if clue == 0:
                continue

            model.add(active[r, c] == 1)
            k = abs(clue)
            left_edges = [h[r, cc] for cc in range(c - 1, -1, -1)]
            right_edges = [h[r, cc] for cc in range(c, VW - 1)]
            up_edges = [v[rr, c] for rr in range(r - 1, -1, -1)]
            down_edges = [v[rr, c] for rr in range(r, VH - 1)]

            len_l = _straight_len_expr(model, left_edges, f"l_{r}_{c}")
            len_r = _straight_len_expr(model, right_edges, f"r_{r}_{c}")
            len_u = _straight_len_expr(model, up_edges, f"u_{r}_{c}")
            len_d = _straight_len_expr(model, down_edges, f"d_{r}_{c}")

            if clue > 0:  # White: straight through, sum of 2 outgoing segments == k
                go_h = model.new_bool_var(f"wh_{r}_{c}")
                go_v = model.new_bool_var(f"wv_{r}_{c}")
                model.add(go_h + go_v == 1)
                if 0 < c < VW - 1:
                    model.add(h[r, c - 1] == 1).only_enforce_if(go_h)
                    model.add(h[r, c] == 1).only_enforce_if(go_h)
                    model.add(len_l + len_r == k).only_enforce_if(go_h)
                else:
                    model.add(go_h == 0)
                if 0 < r < VH - 1:
                    model.add(v[r - 1, c] == 1).only_enforce_if(go_v)
                    model.add(v[r, c] == 1).only_enforce_if(go_v)
                    model.add(len_u + len_d == k).only_enforce_if(go_v)
                else:
                    model.add(go_v == 0)
            else:  # Black: turn here, sum of 2 outgoing segments == k
                h_inc = ([h[r, c - 1]] if c > 0 else []) + ([h[r, c]] if c < VW - 1 else [])
                v_inc = ([v[r - 1, c]] if r > 0 else []) + ([v[r, c]] if r < VH - 1 else [])
                model.add(sum(h_inc) == 1)
                model.add(sum(v_inc) == 1)
                model.add(len_l + len_r + len_u + len_d == k)

    arcs = []
    for r in range(VH):
        for c in range(VW):
            u = r * VW + c
            arcs.append((u, u, active[r, c].negated()))

    for (r, c), var in h.items():
        u = r * VW + c
        w = r * VW + (c + 1)
        d_uw = model.new_bool_var(f"dh_{r}_{c}_f")
        d_wu = model.new_bool_var(f"dh_{r}_{c}_b")
        model.add(d_uw + d_wu == var)
        arcs.append((u, w, d_uw))
        arcs.append((w, u, d_wu))

    for (r, c), var in v.items():
        u = r * VW + c
        w = (r + 1) * VW + c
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
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
    print_banner("Attempting to solve 5x5 Shingoki")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        print(f"Horizontal edges: {len(sol['h'])}, Vertical edges: {len(sol['v'])}")


if __name__ == "__main__":
    main()
