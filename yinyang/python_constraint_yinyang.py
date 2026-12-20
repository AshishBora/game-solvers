"""Yin-Yang puzzle solver using OR-Tools CP-SAT."""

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


class YinYangPuzzle:
    """Yin-Yang puzzle on an `H x W` grid: -1=empty, 0=white(W), 1=black(B)."""

    def __init__(self, grid):
        self.grid = grid
        self.height = len(grid)
        self.width = len(grid[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height):
        cells = decode_rle_cells(task, blank_val=-1, extra_map={"W": 0, "B": 1})
        if len(cells) != width * height:
            raise ValueError(f"Expected {width * height} cells, got {len(cells)}")
        return cls([cells[r * width : (r + 1) * width] for r in range(height)])

    def pretty_print(self):
        sym = {-1: ".", 0: "W", 1: "B"}
        for row in self.grid:
            print(" ".join(sym[v] for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.SIX_BY_SIX:
        return YinYangPuzzle.from_task("iWcBbBeBbWBBbWBd", width=6, height=6)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def _add_connectivity(model, active, H, W, prefix, fixed_root=None):
    """Enforce that all cells with `active[(r, c)] == 1` form a single connected component."""
    N = H * W
    if fixed_root is None:
        is_root = {
            (r, c): model.new_bool_var(f"{prefix}_root_{r}_{c}")
            for r in range(H)
            for c in range(W)
        }
        model.add(sum(is_root.values()) == 1)
        for r in range(H):
            for c in range(W):
                model.add(is_root[(r, c)] <= active[(r, c)])
    else:
        is_root = None

    flow = {}
    for r in range(H):
        for c in range(W):
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < H and 0 <= nc < W:
                    fv = model.new_int_var(0, N, f"{prefix}_f_{r}_{c}_{nr}_{nc}")
                    model.add(fv <= N * active[(r, c)])
                    model.add(fv <= N * active[(nr, nc)])
                    flow[(r, c, nr, nc)] = fv

    for r in range(H):
        for c in range(W):
            if (r, c) == fixed_root:
                continue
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
            if fixed_root is not None:
                model.add(inflow - outflow == active[(r, c)])
            else:
                model.add(inflow - outflow == active[(r, c)]).only_enforce_if(
                    is_root[(r, c)].negated()
                )


def solve_cpsat(puzzle):
    """Solve Yin-Yang using OR-Tools CP-SAT. Returns `{cid: 0|1}` (0=W, 1=B)."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    root_b = None
    root_w = None
    for r in range(H):
        for c in range(W):
            if puzzle.grid[r][c] in (0, 1):
                model.add(x[get_cell_id(r, c)] == puzzle.grid[r][c])
                if puzzle.grid[r][c] == 1 and root_b is None:
                    root_b = (r, c)
                elif puzzle.grid[r][c] == 0 and root_w is None:
                    root_w = (r, c)

    # 1. No 2x2 monochromatic block and no 2x2 checkerboard (planar connectivity cut)
    for r in range(H - 1):
        for c in range(W - 1):
            a = x[get_cell_id(r, c)]
            b = x[get_cell_id(r, c + 1)]
            d = x[get_cell_id(r + 1, c)]
            e = x[get_cell_id(r + 1, c + 1)]
            model.add(a + b + d + e >= 1)
            model.add(a + b + d + e <= 3)
            model.add(a + e - b - d <= 1)
            model.add(a + e - b - d >= -1)

    # 2. Boundary perimeter has at most 2 color transitions (planar Jordan-curve cut)
    perim = (
        [(0, c) for c in range(W)]
        + [(r, W - 1) for r in range(1, H)]
        + [(H - 1, c) for c in range(W - 2, -1, -1)]
        + [(r, 0) for r in range(H - 2, 0, -1)]
    )
    trans = []
    for i in range(len(perim)):
        r1, c1 = perim[i]
        r2, c2 = perim[(i + 1) % len(perim)]
        tv = model.new_bool_var(f"tr_{i}")
        u, v = x[get_cell_id(r1, c1)], x[get_cell_id(r2, c2)]
        model.add(tv >= u - v)
        model.add(tv >= v - u)
        trans.append(tv)
    model.add(sum(trans) <= 2)

    # 3. Single connected component for Black (1) and White (0)
    black = {(r, c): x[get_cell_id(r, c)] for r in range(H) for c in range(W)}
    white = {(r, c): x[get_cell_id(r, c)].negated() for r in range(H) for c in range(W)}
    _add_connectivity(model, black, H, W, "b", fixed_root=root_b)
    _add_connectivity(model, white, H, W, "w", fixed_root=root_w)

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
    print_banner("Attempting to solve 6x6 Yin-Yang")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join("B" if sol[get_cell_id(r, c)] == 1 else "W" for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
