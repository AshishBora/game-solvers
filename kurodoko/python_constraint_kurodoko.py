"""Kurodoko (Kuromasu) puzzle solver using OR-Tools CP-SAT."""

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
    SEVEN_BY_SEVEN = 2


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


def _decode_kurodoko_task(task, width, height):
    """Decode puzzle-kurodoko.com RLE `task` (`a..z` blanks, `_` separator, multi-digit clues)."""
    cells = []
    i = 0
    while i < len(task):
        ch = task[i]
        if "a" <= ch <= "z":
            cells.extend([0] * (ord(ch) - ord("a") + 1))
            i += 1
        elif ch == "_":
            i += 1
        elif ch.isdigit():
            j = i
            while j < len(task) and task[j].isdigit():
                j += 1
            cells.append(int(task[i:j]))
            i = j
        else:
            raise ValueError(f"Unknown task char: {ch!r}")
    if len(cells) != width * height:
        raise ValueError(f"Expected {width * height} cells, got {len(cells)}")
    return [cells[r * width : (r + 1) * width] for r in range(height)]


class KurodokoPuzzle:
    """Kurodoko puzzle on an `H x W` grid: 0=empty, >0=visibility clue."""

    def __init__(self, grid):
        self.grid = grid
        self.height = len(grid)
        self.width = len(grid[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height):
        return cls(_decode_kurodoko_task(task, width, height))

    def pretty_print(self):
        for row in self.grid:
            print(" ".join(f"{v:>2}" if v else " ." for v in row))


def get_puzzle(puzzle_version):
    """Return a sample KurodokoPuzzle for the given `PuzzleVersion`."""
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE:
        return KurodokoPuzzle.from_task("b3e7c6c4e3b", width=5, height=5)
    if puzzle_version == PuzzleVersion.SEVEN_BY_SEVEN:
        return KurodokoPuzzle.from_task("e7c6d9c4d3e8f5b", width=7, height=7)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Kurodoko using OR-Tools CP-SAT. Returns `{cid: 0(white)|1(black)}`."""
    H, W = puzzle.height, puzzle.width
    N = H * W
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    clues = []
    for r in range(H):
        for c in range(W):
            if puzzle.grid[r][c] > 0:
                model.add(x[get_cell_id(r, c)] == 0)
                clues.append((r, c, puzzle.grid[r][c]))

    # 1. No two adjacent black cells
    for r in range(H):
        for c in range(W):
            if c + 1 < W:
                model.add(x[get_cell_id(r, c)] + x[get_cell_id(r, c + 1)] <= 1)
            if r + 1 < H:
                model.add(x[get_cell_id(r, c)] + x[get_cell_id(r + 1, c)] <= 1)

    # 2. Visibility clues
    for r, c, k in clues:
        vis_terms = []
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            prev_reach = None
            t = 1
            while True:
                nr, nc = r + t * dr, c + t * dc
                if not (0 <= nr < H and 0 <= nc < W):
                    break
                is_white = 1 - x[get_cell_id(nr, nc)]
                if t == 1:
                    reach = model.new_bool_var(f"vis_{r}_{c}_{dr}_{dc}_{t}")
                    model.add(reach == is_white)
                else:
                    reach = model.new_bool_var(f"vis_{r}_{c}_{dr}_{dc}_{t}")
                    model.add(reach <= is_white)
                    model.add(reach <= prev_reach)
                    model.add(reach >= is_white + prev_reach - 1)
                vis_terms.append(reach)
                prev_reach = reach
                t += 1
        model.add(1 + sum(vis_terms) == k)

    # 3. White connectivity via single-source flow from first clue (guaranteed white)
    sr, sc = (clues[0][0], clues[0][1]) if clues else (0, 0)
    if not clues:
        model.add(x[get_cell_id(0, 0)] == 0)

    flow = {}
    for r in range(H):
        for c in range(W):
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < H and 0 <= nc < W:
                    fvar = model.new_int_var(0, N, f"f_{r}_{c}_{nr}_{nc}")
                    model.add(fvar <= N * (1 - x[get_cell_id(r, c)]))
                    model.add(fvar <= N * (1 - x[get_cell_id(nr, nc)]))
                    flow[(r, c, nr, nc)] = fvar

    total_white = sum(1 - x[get_cell_id(r, c)] for r in range(H) for c in range(W))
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
            if (r, c) == (sr, sc):
                model.add(outflow - inflow == total_white - 1)
            else:
                model.add(inflow - outflow == 1 - x[get_cell_id(r, c)])

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    """Solve `puzzle` using the requested `SolverVersion`."""
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
    print_banner("Attempting to solve 5x5 Kurodoko")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join("#" if sol[get_cell_id(r, c)] == 1 else "." for c in range(puzzle.width)))


if __name__ == "__main__":
    main()