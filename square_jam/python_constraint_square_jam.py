"""Square Jam puzzle solver using OR-Tools CP-SAT."""

from enum import Enum
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ortools.sat.python import cp_model

from common.grid import print_banner


class PuzzleVersion(Enum):
    EIGHT_BY_EIGHT = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


def _decode_square_jam_task(task, width, height):
    """Decode `task` RLE (`a..z` blanks, `_` separator, digits) into H x W grid."""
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


class SquareJamPuzzle:
    """Square Jam puzzle on an `H x W` grid: 0=empty, >0=required square side length."""

    def __init__(self, grid):
        self.grid = grid
        self.height = len(grid)
        self.width = len(grid[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height):
        return cls(_decode_square_jam_task(task, width, height))

    def pretty_print(self):
        for row in self.grid:
            print(" ".join(f"{v:>2}" if v else " ." for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.EIGHT_BY_EIGHT:
        return SquareJamPuzzle.from_task("i2_2d2b1f3a2h2t2b2b2", width=8, height=8)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Square Jam using OR-Tools CP-SAT. Returns list of `(r0, c0, size)` squares."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()

    squares = []
    sq_vars = []
    cell_cov = {(r, c): [] for r in range(H) for c in range(W)}
    # A square prevents a '+' at (vr, vc) if it contains >= 2 of the 4 cells around (vr, vc)
    vertex_cross = {(vr, vc): [] for vr in range(1, H) for vc in range(1, W)}

    for r0 in range(H):
        for c0 in range(W):
            max_s = min(H - r0, W - c0)
            for s in range(1, max_s + 1):
                valid = True
                for r in range(r0, r0 + s):
                    for c in range(c0, c0 + s):
                        clue = puzzle.grid[r][c]
                        if clue > 0 and clue != s:
                            valid = False
                            break
                    if not valid:
                        break
                if not valid:
                    continue

                var = model.new_bool_var(f"sq_{r0}_{c0}_{s}")
                squares.append((r0, c0, s))
                sq_vars.append(var)
                for r in range(r0, r0 + s):
                    for c in range(c0, c0 + s):
                        cell_cov[(r, c)].append(var)
                # Interior vertices strictly inside or on edges of this square
                for vr in range(r0 + 1, r0 + s):
                    for vc in range(c0, c0 + s + 1):
                        if 1 <= vc < W:
                            vertex_cross[(vr, vc)].append(var)
                for vr in range(r0, r0 + s + 1):
                    if 1 <= vr < H:
                        for vc in range(c0 + 1, c0 + s):
                            vertex_cross[(vr, vc)].append(var)

    for (r, c), cov in cell_cov.items():
        if not cov:
            return None
        model.add(sum(cov) == 1)

    for (vr, vc), crossers in vertex_cross.items():
        # Deduplicate variables in crossers
        uniq = list(dict.fromkeys(crossers))
        model.add(sum(uniq) >= 1)

    solver = cp_model.CpSolver()
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    return [sq for sq, var in zip(squares, sq_vars) if solver.value(var) == 1]


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.EIGHT_BY_EIGHT)
    print_banner("Attempting to solve 8x8 Square Jam")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        print(f"Squares ({len(sol)}):", sol)


if __name__ == "__main__":
    main()
