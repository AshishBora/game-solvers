"""Shakashaka puzzle solver using OR-Tools CP-SAT."""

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
    FIVE_BY_FIVE = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


# Valid 8-sector cyclic white/black patterns around any grid vertex:
# - all black (0) or all white (8)
# - 1 contiguous arc of 2 white sectors (90 deg corner)
# - 1 contiguous arc of 4 white sectors (180 deg straight edge)
# - 2 opposite 90 deg corners (11001100 rotated)
def _build_valid_vertex_patterns():
    """All 8-bit cyclic patterns whose maximal 1-runs have length 2, 4, or 8."""
    patterns = []
    for mask in range(256):
        bits = [(mask >> i) & 1 for i in range(8)]
        if all(b == 0 for b in bits) or all(b == 1 for b in bits):
            patterns.append(tuple(bits))
            continue
        # Rotate so bit 0 is 1 and bit 7 is 0
        start = next(i for i in range(8) if bits[i] == 1 and bits[(i - 1) % 8] == 0)
        rot = [bits[(start + k) % 8] for k in range(8)]
        runs = []
        cur = 0
        for b in rot:
            if b == 1:
                cur += 1
            elif cur:
                runs.append(cur)
                cur = 0
        if cur:
            runs.append(cur)
        if all(r in (2, 4) for r in runs):
            patterns.append(tuple(bits))
    return sorted(patterns)


VALID_VERTEX_PATTERNS = _build_valid_vertex_patterns()

# For white cell state k in 0..4 (0=empty, 1=NW, 2=NE, 3=SE, 4=SW):
# (s2, s3) at NW vertex, (s4, s5) at NE vertex, (s6, s7) at SE vertex, (s0, s1) at SW vertex
CORNER_SECTORS = {
    0: {"nw": (1, 1), "ne": (1, 1), "se": (1, 1), "sw": (1, 1)},
    1: {"nw": (0, 0), "ne": (1, 0), "se": (1, 1), "sw": (0, 1)},
    2: {"nw": (0, 1), "ne": (0, 0), "se": (1, 0), "sw": (1, 1)},
    3: {"nw": (1, 1), "ne": (0, 1), "se": (0, 0), "sw": (1, 0)},
    4: {"nw": (1, 0), "ne": (1, 1), "se": (0, 1), "sw": (0, 0)},
}


class ShakashakaPuzzle:
    """Shakashaka puzzle: -1=white, -2=black, 0..4=numbered black clue."""

    def __init__(self, grid):
        self.grid = grid
        self.height = len(grid)
        self.width = len(grid[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height):
        cells = decode_rle_cells(task, blank_val=-1, extra_map={"B": -2})
        if len(cells) != width * height:
            raise ValueError(f"Expected {width * height} cells, got {len(cells)}")
        return cls([cells[r * width : (r + 1) * width] for r in range(height)])

    def pretty_print(self):
        for row in self.grid:
            print(" ".join("." if v == -1 else ("#" if v == -2 else str(v)) for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE:
        return ShakashakaPuzzle.from_task("dBBcBaBj3b", width=5, height=5)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Shakashaka using OR-Tools CP-SAT. Returns `{cid: 0..4}` for white cells."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()

    states = {}
    for r in range(H):
        for c in range(W):
            if puzzle.grid[r][c] == -1:
                sv = [model.new_bool_var(f"s_{r}_{c}_{k}") for k in range(5)]
                model.add(sum(sv) == 1)
                states[(r, c)] = sv

    # 1. Numbered black cell clues
    for r in range(H):
        for c in range(W):
            clue = puzzle.grid[r][c]
            if clue >= 0:
                adj_tris = []
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if (nr, nc) in states:
                        adj_tris.append(1 - states[(nr, nc)][0])
                model.add(sum(adj_tris) == clue)

    # 2. Helper to get (sec_a, sec_b) for a cell's corner at vertex (vr, vc)
    zero = model.new_constant(0)

    def _corner(r, c, corner_name):
        if not (0 <= r < H and 0 <= c < W) or puzzle.grid[r][c] != -1:
            return zero, zero
        sv = states[(r, c)]
        a = sum(sv[k] for k in range(5) if CORNER_SECTORS[k][corner_name][0] == 1)
        b = sum(sv[k] for k in range(5) if CORNER_SECTORS[k][corner_name][1] == 1)
        va = model.new_bool_var(f"sec_{r}_{c}_{corner_name}_a")
        vb = model.new_bool_var(f"sec_{r}_{c}_{corner_name}_b")
        model.add(va == a)
        model.add(vb == b)
        return va, vb

    # 3. Every grid vertex must have a valid 8-sector white/black pattern
    for vr in range(H + 1):
        for vc in range(W + 1):
            s0, s1 = _corner(vr - 1, vc, "sw")
            s2, s3 = _corner(vr, vc, "nw")
            s4, s5 = _corner(vr, vc - 1, "ne")
            s6, s7 = _corner(vr - 1, vc - 1, "se")
            model.add_allowed_assignments([s0, s1, s2, s3, s4, s5, s6, s7], VALID_VERTEX_PATTERNS)

    solver = cp_model.CpSolver()
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None

    res = {}
    for (r, c), sv in states.items():
        for k in range(5):
            if solver.value(sv[k]) == 1:
                res[get_cell_id(r, c)] = k
                break
    return res


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
    print_banner("Attempting to solve 5x5 Shakashaka")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            row = [
                str(sol[get_cell_id(r, c)]) if puzzle.grid[r][c] == -1 else "#"
                for c in range(puzzle.width)
            ]
            print(" ".join(row))


if __name__ == "__main__":
    main()
