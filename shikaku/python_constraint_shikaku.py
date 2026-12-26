"""Shikaku puzzle solver using OR-Tools CP-SAT exact rectangle cover."""

from collections import defaultdict
from enum import Enum
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ortools.sat.python import cp_model

from common.cpsat import solve_cp_model
from common.grid import print_banner


class PuzzleVersion(Enum):
    FIVE_BY_FIVE = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


def _decode_multidigit_rle(rle, blank_val=0):
    cells = []
    i, n = 0, len(rle)
    while i < n:
        ch = rle[i]
        if "a" <= ch <= "z":
            cells.extend([blank_val] * (ord(ch) - ord("a") + 1))
            i += 1
        elif ch == "_":
            i += 1
        elif ch.isdigit():
            j = i
            while j < n and rle[j].isdigit():
                j += 1
            cells.append(int(rle[i:j]))
            i = j
        else:
            raise ValueError(f"Unknown RLE char: {ch!r}")
    return cells


class ShikakuPuzzle:
    """Shikaku puzzle: `width`, `height`, and `clues` list of `(r, c, area)`."""

    def __init__(self, width, height, clues):
        self.width = width
        self.height = height
        self.clues = list(clues)

    @classmethod
    def from_task(cls, task, width, height):
        flat = _decode_multidigit_rle(task.strip(), blank_val=0)
        if len(flat) < width * height:
            flat.extend([0] * (width * height - len(flat)))
        clues = [
            (r, c, flat[r * width + c])
            for r in range(height)
            for c in range(width)
            if flat[r * width + c] > 0
        ]
        return cls(width, height, clues)

    def pretty_print(self):
        print(f"Shikaku {self.width}x{self.height}: {len(self.clues)} clues")


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE:
        return ShikakuPuzzle.from_task("c3a2b3a2_2_2d2_2_5a2c", width=5, height=5)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Shikaku using OR-Tools CP-SAT. Returns list of `(r1, c1, r2, c2)` rectangles."""
    H, W = puzzle.height, puzzle.width
    # Prefix sum of clue counts for O(1) check that a rectangle contains only 1 clue
    pref = [[0] * (W + 1) for _ in range(H + 1)]
    for r, c, _ in puzzle.clues:
        pref[r + 1][c + 1] = 1
    for r in range(1, H + 1):
        for c in range(1, W + 1):
            pref[r][c] += pref[r - 1][c] + pref[r][c - 1] - pref[r - 1][c - 1]

    def clue_count(r1, c1, r2, c2):
        return pref[r2 + 1][c2 + 1] - pref[r1][c2 + 1] - pref[r2 + 1][c1] + pref[r1][c1]

    model = cp_model.CpModel()
    rects = []  # ((r1, c1, r2, c2), var)
    cell_cover = defaultdict(list)

    for idx, (cr, cc, area) in enumerate(puzzle.clues):
        clue_vars = []
        for rh in range(1, area + 1):
            if area % rh != 0:
                continue
            rw = area // rh
            if rh > H or rw > W:
                continue
            r1_min = max(0, cr - rh + 1)
            r1_max = min(cr, H - rh)
            c1_min = max(0, cc - rw + 1)
            c1_max = min(cc, W - rw)
            for r1 in range(r1_min, r1_max + 1):
                r2 = r1 + rh - 1
                for c1 in range(c1_min, c1_max + 1):
                    c2 = c1 + rw - 1
                    if clue_count(r1, c1, r2, c2) != 1:
                        continue
                    v = model.new_bool_var(f"rect_{idx}_{r1}_{c1}_{r2}_{c2}")
                    rects.append(((r1, c1, r2, c2), v))
                    clue_vars.append(v)
                    for rr in range(r1, r2 + 1):
                        for cc2 in range(c1, c2 + 1):
                            cell_cover[(rr, cc2)].append(v)
        model.add(sum(clue_vars) == 1)

    for r in range(H):
        for c in range(W):
            model.add(sum(cell_cover[(r, c)]) == 1)

    var_map = {i: v for i, (_, v) in enumerate(rects)}
    raw = solve_cp_model(model, var_map)
    if raw is None:
        return None
    return [rect for i, (rect, _) in enumerate(rects) if raw[i] == 1]


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
    print_banner("Attempting to solve 5x5 Shikaku")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        print(f"Found {len(sol)} rectangles: {sol}")


if __name__ == "__main__":
    main()
