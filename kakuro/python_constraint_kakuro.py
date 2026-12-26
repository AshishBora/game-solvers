"""Kakuro puzzle solver using OR-Tools CP-SAT."""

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
    EIGHT_BY_EIGHT = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class KakuroPuzzle:
    """Kakuro puzzle: `width`, `height`, `grid` (`-2`=wall, `0`=playable, `>0`=across*100+down), and `runs`."""

    def __init__(self, width, height, grid):
        self.width = width
        self.height = height
        self.grid = [list(row) for row in grid]
        self.playable = [
            (r, c)
            for r in range(height)
            for c in range(width)
            if self.grid[r][c] == 0
        ]
        self.runs = self._extract_runs()

    def _extract_runs(self):
        runs = []
        for r in range(self.height):
            for c in range(self.width):
                val = self.grid[r][c]
                if val <= 0:
                    continue
                across = val // 100
                down = val % 100
                if across > 0:
                    cells = []
                    cc = c + 1
                    while cc < self.width and self.grid[r][cc] == 0:
                        cells.append((r, cc))
                        cc += 1
                    if cells:
                        runs.append((across, cells))
                if down > 0:
                    cells = []
                    rr = r + 1
                    while rr < self.height and self.grid[rr][c] == 0:
                        cells.append((rr, c))
                        rr += 1
                    if cells:
                        runs.append((down, cells))
        return runs

    @classmethod
    def from_task(cls, task, width, height):
        cells = []
        i = 0
        s = task.strip()
        n = len(s)
        while i < n:
            ch = s[i]
            if ch == "B":
                cells.append(-2)
                i += 1
            elif ch == "_":
                i += 1
            elif "a" <= ch <= "z":
                cells.extend([0] * (ord(ch) - ord("a") + 1))
                i += 1
            elif ch.isdigit():
                j = i
                while j < n and s[j].isdigit():
                    j += 1
                cells.append(int(s[i:j]))
                i = j
            else:
                i += 1
        if len(cells) != width * height:
            raise ValueError(f"Expected {width * height} cells, decoded {len(cells)}")
        grid = [cells[r * width : (r + 1) * width] for r in range(height)]
        return cls(width, height, grid)

    def pretty_print(self):
        print(f"Kakuro {self.width}x{self.height}: {len(self.playable)} playable cells, {len(self.runs)} runs")


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.EIGHT_BY_EIGHT:
        return KakuroPuzzle.from_task(
            "B_7_21B_3_21BB_500b304b5B_2100fBB_804b705bB_300b810b6B_2200fBB_400b500bBBBBBBBBB",
            width=8,
            height=8,
        )
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Kakuro using OR-Tools CP-SAT. Returns `{cid: 1..9}` for playable cells."""
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_int_var(1, 9, get_cell_id(r, c))
        for r, c in puzzle.playable
    }

    for target, cells in puzzle.runs:
        vars_in_run = [x[get_cell_id(r, c)] for r, c in cells]
        model.add(sum(vars_in_run) == target)
        model.add_all_different(vars_in_run)

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.EIGHT_BY_EIGHT)
    print_banner("Attempting to solve 8x8 Kakuro")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(
                " ".join(
                    str(sol[get_cell_id(r, c)]) if puzzle.grid[r][c] == 0 else "#"
                    for c in range(puzzle.width)
                )
            )


if __name__ == "__main__":
    main()
