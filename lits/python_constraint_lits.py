"""LITS (Nurikabe-Tetromino) puzzle solver using OR-Tools CP-SAT."""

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
    SIX_BY_SIX = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


# Canonical normalized tetrominoes (up to rotation/reflection) for L, I, T, S
def _normalize(coords):
    min_r = min(r for r, _ in coords)
    min_c = min(c for _, c in coords)
    return tuple(sorted((r - min_r, c - min_c) for r, c in coords))


def _all_orientations(base):
    res = set()
    pts = list(base)
    for _ in range(4):
        pts = [(c, -r) for r, c in pts]
        res.add(_normalize(pts))
        res.add(_normalize([(-r, c) for r, c in pts]))
    return res


TETROMINO_BASES = {
    "L": ((0, 0), (1, 0), (2, 0), (2, 1)),
    "I": ((0, 0), (0, 1), (0, 2), (0, 3)),
    "T": ((0, 0), (0, 1), (0, 2), (1, 1)),
    "S": ((0, 0), (0, 1), (1, 1), (1, 2)),
}
SHAPE_ORIENTATIONS = {name: _all_orientations(base) for name, base in TETROMINO_BASES.items()}
SHAPES = ("L", "I", "T", "S")


def _connected_4_subsets(cells):
    """Return all 4-cell connected subsets of `cells` with their L/I/T/S shape (excluding O)."""
    cell_set = set(cells)
    found = {}
    for start in cells:
        stack = [frozenset([start])]
        seen = {frozenset([start])}
        while stack:
            cur = stack.pop()
            if len(cur) == 4:
                norm = _normalize(cur)
                for shape, orients in SHAPE_ORIENTATIONS.items():
                    if norm in orients:
                        found[cur] = shape
                        break
                continue
            for r, c in cur:
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nxt = (r + dr, c + dc)
                    if nxt in cell_set and nxt not in cur:
                        ns = cur | {nxt}
                        if ns not in seen:
                            seen.add(ns)
                            stack.append(ns)
    return list(found.items())


class LITSPuzzle:
    """LITS puzzle defined by an `H x W` grid of region IDs."""

    def __init__(self, areas):
        self.areas = areas
        self.height = len(areas)
        self.width = len(areas[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height):
        vals = [int(x) for x in task.strip().split(",")]
        if len(vals) != width * height:
            raise ValueError(f"Expected {width * height} region IDs, got {len(vals)}")
        return cls([vals[r * width : (r + 1) * width] for r in range(height)])

    def pretty_print(self):
        for row in self.areas:
            print(" ".join(f"{v:>2}" for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.SIX_BY_SIX:
        return LITSPuzzle.from_task(
            "1,1,1,2,2,2,3,1,1,2,2,4,3,5,1,1,2,4,3,5,5,5,5,4,3,3,5,6,4,4,3,3,3,6,6,6",
            width=6,
            height=6,
        )
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve LITS using OR-Tools CP-SAT."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    regions = {}
    for r in range(H):
        for c in range(W):
            regions.setdefault(puzzle.areas[r][c], []).append((r, c))

    # 1. Each region gets exactly 1 valid L/I/T/S tetromino
    region_shape = {}
    for reg_id, cells in regions.items():
        placements = _connected_4_subsets(cells)
        if not placements:
            return None
        p_vars = [model.new_bool_var(f"reg_{reg_id}_{idx}") for idx in range(len(placements))]
        model.add(sum(p_vars) == 1)
        for r, c in cells:
            model.add(
                x[get_cell_id(r, c)]
                == sum(p_vars[idx] for idx, (pset, _) in enumerate(placements) if (r, c) in pset)
            )
        for shape in SHAPES:
            s_var = model.new_bool_var(f"reg_{reg_id}_shape_{shape}")
            model.add(
                s_var == sum(p_vars[idx] for idx, (_, sh) in enumerate(placements) if sh == shape)
            )
            region_shape[(reg_id, shape)] = s_var

    # 2. Adjacent regions cannot share the same shape if their shaded cells touch
    adj_pairs = set()
    for r in range(H):
        for c in range(W):
            b1 = puzzle.areas[r][c]
            for dr, dc in ((1, 0), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < H and 0 <= nc < W:
                    b2 = puzzle.areas[nr][nc]
                    if b1 != b2:
                        adj_pairs.add(((r, c), (nr, nc), b1, b2))

    for (r1, c1), (r2, c2), b1, b2 in adj_pairs:
        both_shaded = model.new_bool_var(f"touch_{r1}_{c1}_{r2}_{c2}")
        model.add(both_shaded >= x[get_cell_id(r1, c1)] + x[get_cell_id(r2, c2)] - 1)
        for shape in SHAPES:
            model.add(
                both_shaded + region_shape[(b1, shape)] + region_shape[(b2, shape)] <= 2
            )

    # 3. No 2x2 shaded blocks
    for r in range(H - 1):
        for c in range(W - 1):
            model.add(
                x[get_cell_id(r, c)]
                + x[get_cell_id(r + 1, c)]
                + x[get_cell_id(r, c + 1)]
                + x[get_cell_id(r + 1, c + 1)]
                <= 3
            )

    # 4. All shaded cells form a single connected component (flow from chosen root)
    num_shaded = 4 * len(regions)
    is_root = {
        (r, c): model.new_bool_var(f"root_{r}_{c}")
        for r in range(H)
        for c in range(W)
    }
    model.add(sum(is_root.values()) == 1)
    for r in range(H):
        for c in range(W):
            model.add(is_root[(r, c)] <= x[get_cell_id(r, c)])

    flow = {}
    for r in range(H):
        for c in range(W):
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < H and 0 <= nc < W:
                    fv = model.new_int_var(0, num_shaded, f"f_{r}_{c}_{nr}_{nc}")
                    model.add(fv <= num_shaded * x[get_cell_id(r, c)])
                    model.add(fv <= num_shaded * x[get_cell_id(nr, nc)])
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
            model.add(inflow - outflow == x[get_cell_id(r, c)] - num_shaded * is_root[(r, c)])

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
    print_banner("Attempting to solve 6x6 LITS")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join("#" if sol[get_cell_id(r, c)] == 1 else "." for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
