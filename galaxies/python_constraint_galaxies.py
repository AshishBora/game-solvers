"""Galaxies (Tentai Show) puzzle solver using OR-Tools CP-SAT."""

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
    FIVE_BY_FIVE = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


def decode_stars(task, width, height):
    """Decode `task` into a list of `(X, Y)` galaxy centers in doubled 0-indexed coordinates.

    Doubled coordinates live on a `(2W-1) x (2H-1)` lattice: `(even, even)` is a cell center,
    `(odd, even)` / `(even, odd)` is an edge midpoint, and `(odd, odd)` is a vertex.
    Letters `a..y` skip `v - 1` positions then place a star; `z` skips 25 positions.
    """
    dw, dh = 2 * width - 1, 2 * height - 1
    stars = []
    pos = -1
    for ch in task:
        if "a" <= ch <= "y":
            pos += ord(ch) - ord("a") + 1
            stars.append((pos % dw, pos // dw))
        elif ch == "z":
            pos += 25
        else:
            raise ValueError(f"Unknown task char: {ch!r}")
    if stars and stars[-1][1] >= dh:
        raise ValueError("Decoded star outside of the lattice")
    return stars


class GalaxiesPuzzle:
    """Galaxies puzzle on an `H x W` grid with galaxy centers in doubled coordinates."""

    def __init__(self, stars, width, height):
        self.stars = stars
        self.width = width
        self.height = height

    @classmethod
    def from_task(cls, task, width, height):
        return cls(decode_stars(task, width, height), width, height)

    def pretty_print(self):
        print(f"Galaxies {self.height}x{self.width}: centers (X, Y) = {self.stars}")


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE:
        return GalaxiesPuzzle.from_task("bomzgef", width=5, height=5)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Galaxies using OR-Tools CP-SAT. Returns `{cid: star_index}` (region of each cell)."""
    H, W = puzzle.height, puzzle.width
    n_cells = H * W
    model = cp_model.CpModel()

    x = {}  # (r, c, k) -> BoolVar
    core = set()
    owner_of_core = {}
    for k, (sx, sy) in enumerate(puzzle.stars):
        for r in {sy // 2, (sy + 1) // 2}:
            for c in {sx // 2, (sx + 1) // 2}:
                core.add((r, c))
                owner_of_core[(r, c)] = k

    cands = {(r, c): [] for r in range(H) for c in range(W)}
    for k, (sx, sy) in enumerate(puzzle.stars):
        for r in range(H):
            for c in range(W):
                mr, mc = sy - r, sx - c
                if not (0 <= mr < H and 0 <= mc < W):
                    continue
                if (r, c) in owner_of_core and owner_of_core[(r, c)] != k:
                    continue
                x[(r, c, k)] = model.new_bool_var(f"x_{r}_{c}_{k}")
                cands[(r, c)].append(k)

    reg = {}
    for r in range(H):
        for c in range(W):
            ks = cands[(r, c)]
            if not ks:
                return None
            model.add_exactly_one(x[(r, c, k)] for k in ks)
            reg[get_cell_id(r, c)] = model.new_int_var_from_domain(
                cp_model.Domain.from_values(ks), f"reg_{r}_{c}"
            )
            model.add(reg[get_cell_id(r, c)] == sum(k * x[(r, c, k)] for k in ks))

    # 1. Rotational symmetry about each center and forced core cells
    for k, (sx, sy) in enumerate(puzzle.stars):
        for r in range(H):
            for c in range(W):
                if (r, c, k) not in x:
                    continue
                mr, mc = sy - r, sx - c
                if (mr, mc, k) not in x:
                    model.add(x[(r, c, k)] == 0)
                else:
                    model.add(x[(r, c, k)] == x[(mr, mc, k)])
    for (r, c), k in owner_of_core.items():
        model.add(x[(r, c, k)] == 1)

    # 2. Connectivity: every non-core cell has a same-region neighbor with a strictly lower level
    level = {
        (r, c): model.new_int_var(0, n_cells, f"lvl_{r}_{c}")
        for r in range(H)
        for c in range(W)
    }
    for r in range(H):
        for c in range(W):
            if (r, c) in core:
                model.add(level[(r, c)] == 0)
                continue
            closers = []
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if not (0 <= nr < H and 0 <= nc < W):
                    continue
                cl = model.new_bool_var(f"cl_{r}_{c}_{nr}_{nc}")
                model.add(reg[get_cell_id(r, c)] == reg[get_cell_id(nr, nc)]).only_enforce_if(cl)
                model.add(level[(nr, nc)] + 1 <= level[(r, c)]).only_enforce_if(cl)
                closers.append(cl)
            model.add(sum(closers) >= 1)

    return solve_cp_model(model, reg)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
    print_banner("Attempting to solve 5x5 Galaxies")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join(f"{sol[get_cell_id(r, c)]:>2}" for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
