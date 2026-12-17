"""Battleships puzzle solver using OR-Tools CP-SAT."""

from enum import Enum
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ortools.sat.python import cp_model

from common.cpsat import solve_cp_model
from common.grid import get_cell_id, print_banner

FLEET = {
    6: [3, 2, 1],
    8: [3, 3, 2, 1],
    10: [4, 3, 2, 1],
    15: [5, 4, 3, 2, 1],
    20: [7, 6, 5, 4, 3, 2, 1],
    25: [8, 7, 6, 5, 4, 3, 2, 1],
    30: [9, 8, 7, 6, 5, 4, 3, 2, 1],
}


class PuzzleVersion(Enum):
    SIX_BY_SIX = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class BattleshipsPuzzle:
    """Battleships puzzle: `col_clues`, `row_clues`, `locked` (-1=empty, 0=water, 1..6=ship), `fleet`."""

    def __init__(self, col_clues, row_clues, locked, fleet=None):
        self.col_clues = list(col_clues)
        self.row_clues = list(row_clues)
        self.locked = locked
        self.width = len(self.col_clues)
        self.height = len(self.row_clues)
        self.fleet = fleet if fleet is not None else FLEET[self.width]

    @classmethod
    def from_task(cls, task, width, height):
        p0, p1 = (task.strip().split(";") + [""])[:2]
        clues = [int(x) for x in p0.split(",")]
        col_clues = clues[:width]
        row_clues = clues[width : width + height]
        cells = [-1] * (width * height)
        idx = 0
        for ch in p1:
            if ch.isdigit():
                cells[idx] = int(ch)
                idx += 1
            else:
                idx += ord(ch) - ord("a") + 1
        locked = [cells[r * width : (r + 1) * width] for r in range(height)]
        return cls(col_clues, row_clues, locked)

    def pretty_print(self):
        print("Col:", self.col_clues)
        print("Row:", self.row_clues)


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.SIX_BY_SIX:
        return BattleshipsPuzzle.from_task("0,2,2,4,0,2,3,0,3,0,2,2;q0q0", width=6, height=6)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Battleships using OR-Tools CP-SAT."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    # 1. Row & column clues
    for r, target in enumerate(puzzle.row_clues):
        model.add(sum(x[get_cell_id(r, c)] for c in range(W)) == target)
    for c, target in enumerate(puzzle.col_clues):
        model.add(sum(x[get_cell_id(r, c)] for r in range(H)) == target)

    # 2. No diagonal touching
    for r in range(H - 1):
        for c in range(W - 1):
            model.add(x[get_cell_id(r, c)] + x[get_cell_id(r + 1, c + 1)] <= 1)
            model.add(x[get_cell_id(r, c + 1)] + x[get_cell_id(r + 1, c)] <= 1)

    # 3. Locked clues (-1=empty, 0=water, 1=sub, 2=top, 3=bottom, 4=left, 5=right, 6=mid)
    def _water(rr, cc):
        if 0 <= rr < H and 0 <= cc < W:
            model.add(x[get_cell_id(rr, cc)] == 0)

    def _ship(rr, cc):
        if 0 <= rr < H and 0 <= cc < W:
            model.add(x[get_cell_id(rr, cc)] == 1)
        else:
            model.add_bool_or([])  # infeasible

    for r in range(H):
        for c in range(W):
            v = puzzle.locked[r][c]
            if v == 0:
                _water(r, c)
            elif v in (1, 2, 3, 4, 5, 6):
                _ship(r, c)
                if v == 1:
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        _water(r + dr, c + dc)
                elif v == 3:  # top end
                    _water(r - 1, c)
                    _ship(r + 1, c)
                elif v == 5:  # bottom end
                    _water(r + 1, c)
                    _ship(r - 1, c)
                elif v == 6:  # left end
                    _water(r, c - 1)
                    _ship(r, c + 1)
                elif v == 4:  # right end
                    _water(r, c + 1)
                    _ship(r, c - 1)
                elif v == 2:  # middle
                    horiz = model.new_bool_var(f"midh_{r}_{c}")
                    if 0 < c < W - 1:
                        model.add(x[get_cell_id(r, c - 1)] == 1).only_enforce_if(horiz)
                        model.add(x[get_cell_id(r, c + 1)] == 1).only_enforce_if(horiz)
                    else:
                        model.add(horiz == 0)
                    if 0 < r < H - 1:
                        model.add(x[get_cell_id(r - 1, c)] == 1).only_enforce_if(horiz.negated())
                        model.add(x[get_cell_id(r + 1, c)] == 1).only_enforce_if(horiz.negated())
                    else:
                        model.add(horiz == 1)

    # 4. Exact fleet counts
    # Length 1 (submarines)
    sub_vars = []
    for r in range(H):
        for c in range(W):
            sv = model.new_bool_var(f"sub_{r}_{c}")
            model.add(sv <= x[get_cell_id(r, c)])
            nbrs = [
                x[get_cell_id(r + dr, c + dc)]
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
                if 0 <= r + dr < H and 0 <= c + dc < W
            ]
            for nv in nbrs:
                model.add(sv <= 1 - nv)
            model.add(sv >= x[get_cell_id(r, c)] - sum(nbrs))
            sub_vars.append(sv)
    model.add(sum(sub_vars) == puzzle.fleet[0])

    # Length >= 2 ships (horizontal and vertical maximal segments)
    for idx in range(1, len(puzzle.fleet)):
        L = idx + 1
        target_cnt = puzzle.fleet[idx]
        ship_vars = []
        # Horizontal
        for r in range(H):
            for c in range(W - L + 1):
                hv = model.new_bool_var(f"hs_{L}_{r}_{c}")
                seg = [x[get_cell_id(r, c + k)] for k in range(L)]
                ends = []
                if c > 0:
                    ends.append(x[get_cell_id(r, c - 1)])
                if c + L < W:
                    ends.append(x[get_cell_id(r, c + L)])
                for s in seg:
                    model.add(hv <= s)
                for e in ends:
                    model.add(hv <= 1 - e)
                model.add(hv >= sum(seg) - (L - 1) - sum(ends))
                ship_vars.append(hv)
        # Vertical
        for r in range(H - L + 1):
            for c in range(W):
                vv = model.new_bool_var(f"vs_{L}_{r}_{c}")
                seg = [x[get_cell_id(r + k, c)] for k in range(L)]
                ends = []
                if r > 0:
                    ends.append(x[get_cell_id(r - 1, c)])
                if r + L < H:
                    ends.append(x[get_cell_id(r + L, c)])
                for s in seg:
                    model.add(vv <= s)
                for e in ends:
                    model.add(vv <= 1 - e)
                model.add(vv >= sum(seg) - (L - 1) - sum(ends))
                ship_vars.append(vv)
        model.add(sum(ship_vars) == target_cnt)

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
    print_banner("Attempting to solve 6x6 Battleships")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join("#" if sol[get_cell_id(r, c)] == 1 else "." for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
