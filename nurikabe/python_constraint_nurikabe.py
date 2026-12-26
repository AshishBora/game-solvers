"""Nurikabe puzzle solver using OR-Tools CP-SAT."""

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


class NurikabePuzzle:
    """Nurikabe puzzle: `width`, `height`, `clues` list of `(r, c, size)`."""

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
        print(f"Nurikabe {self.width}x{self.height}: {len(self.clues)} islands")


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE:
        return NurikabePuzzle.from_task("i2_5h1_5d", width=5, height=5)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Nurikabe using OR-Tools CP-SAT. Returns `{cid: 1 if black else 0}`."""
    H, W = puzzle.height, puzzle.width
    N = H * W
    clues = puzzle.clues
    clue_pos = {(r, c): idx for idx, (r, c, _) in enumerate(clues)}

    model = cp_model.CpModel()
    black = {(r, c): model.new_bool_var(f"b_{r}_{c}") for r in range(H) for c in range(W)}

    # Reachable cells per island (Manhattan distance < size, not another clue)
    isl_vars = {}  # (k, r, c) -> BoolVar
    cell_isl = {(r, c): [] for r in range(H) for c in range(W)}

    for k, (cr, cc, size) in enumerate(clues):
        model.add(black[(cr, cc)] == 0)
        reach = []
        for r in range(max(0, cr - size + 1), min(H, cr + size)):
            rem = size - 1 - abs(r - cr)
            for c in range(max(0, cc - rem), min(W, cc + rem + 1)):
                if (r, c) in clue_pos and clue_pos[(r, c)] != k:
                    continue
                v = model.new_bool_var(f"i_{k}_{r}_{c}")
                isl_vars[(k, r, c)] = v
                cell_isl[(r, c)].append((k, v))
                reach.append((r, c))
        model.add(isl_vars[(k, cr, cc)] == 1)
        model.add(sum(isl_vars[(k, r, c)] for r, c in reach) == size)

        # Island connectivity via level-parent rooted at (cr, cc)
        if size > 1:
            reach_set = set(reach)
            dist = {(cr, cc): model.new_int_var(0, 0, f"d_{k}_root")}
            for r, c in reach:
                if (r, c) != (cr, cc):
                    dist[(r, c)] = model.new_int_var(1, size - 1, f"d_{k}_{r}_{c}")
            for r, c in reach:
                if (r, c) == (cr, cc):
                    continue
                vk = isl_vars[(k, r, c)]
                pars = []
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if (nr, nc) in reach_set:
                        p = model.new_bool_var(f"p_{k}_{r}_{c}_{nr}_{nc}")
                        model.add_implication(p, isl_vars[(k, nr, nc)])
                        model.add(dist[(r, c)] >= dist[(nr, nc)] + 1).only_enforce_if(p)
                        pars.append(p)
                model.add(sum(pars) == vk)

    # Every cell is either black or belongs to exactly one island
    for r in range(H):
        for c in range(W):
            model.add(black[(r, c)] + sum(v for _, v in cell_isl[(r, c)]) == 1)

    # Different islands cannot touch orthogonally: is_k[u] - is_k[v] <= black[v]
    for (k, r, c), vk in isl_vars.items():
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < H and 0 <= nc < W:
                vn = isl_vars.get((k, nr, nc), 0)
                model.add(vk - vn <= black[(nr, nc)])

    # No 2x2 black block
    for r in range(H - 1):
        for c in range(W - 1):
            model.add(
                black[(r, c)] + black[(r, c + 1)] + black[(r + 1, c)] + black[(r + 1, c + 1)] <= 3
            )

    # Black sea single connected component
    total_black = N - sum(s for _, _, s in clues)
    if total_black > 1:
        b_root = {(r, c): model.new_bool_var(f"br_{r}_{c}") for r in range(H) for c in range(W)}
        model.add(sum(b_root.values()) == 1)
        b_lvl = {(r, c): model.new_int_var(0, total_black - 1, f"bl_{r}_{c}") for r in range(H) for c in range(W)}
        for r in range(H):
            for c in range(W):
                model.add_implication(b_root[(r, c)], black[(r, c)])
                model.add(b_lvl[(r, c)] == 0).only_enforce_if(b_root[(r, c)])
                pars = []
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < H and 0 <= nc < W:
                        p = model.new_bool_var(f"bp_{r}_{c}_{nr}_{nc}")
                        model.add_implication(p, black[(nr, nc)])
                        model.add(b_lvl[(r, c)] >= b_lvl[(nr, nc)] + 1).only_enforce_if(p)
                        pars.append(p)
                model.add(sum(pars) + b_root[(r, c)] == black[(r, c)])

    var_map = {get_cell_id(r, c): black[(r, c)] for r in range(H) for c in range(W)}
    return solve_cp_model(model, var_map)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
    print_banner("Attempting to solve 5x5 Nurikabe")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join("#" if sol[get_cell_id(r, c)] else "." for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
