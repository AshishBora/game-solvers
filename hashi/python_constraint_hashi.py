"""Hashi (Bridges) puzzle solver using OR-Tools CP-SAT."""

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
from common.puzzle_loop import decode_rle_cells


class PuzzleVersion(Enum):
    SEVEN_BY_SEVEN = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


class HashiPuzzle:
    """Hashi puzzle: `width`, `height`, `islands` list of `(r, c, clue)`."""

    def __init__(self, width, height, islands):
        self.width = width
        self.height = height
        self.islands = list(islands)

    @classmethod
    def from_task(cls, task, width, height):
        flat = decode_rle_cells(task.strip(), blank_val=0)
        if len(flat) < width * height:
            flat.extend([0] * (width * height - len(flat)))
        islands = [
            (r, c, flat[r * width + c])
            for r in range(height)
            for c in range(width)
            if flat[r * width + c] > 0
        ]
        return cls(width, height, islands)

    def pretty_print(self):
        print(f"Hashi {self.width}x{self.height}: {len(self.islands)} islands")


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.SEVEN_BY_SEVEN:
        return HashiPuzzle.from_task("3e4g5e5i3c4g3a4a2a1", width=7, height=7)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Hashi using OR-Tools CP-SAT. Returns dict `{((r1, c1), (r2, c2)): 1 or 2}`."""
    islands = puzzle.islands
    k = len(islands)
    pos_to_idx = {(r, c): i for i, (r, c, _) in enumerate(islands)}

    # Build candidate horizontal & vertical segments
    h_segs = []  # (u, v, r, c1, c2)
    v_segs = []  # (u, v, c, r1, r2)
    for i, (r, c, _) in enumerate(islands):
        # Right
        for cc in range(c + 1, puzzle.width):
            if (r, cc) in pos_to_idx:
                h_segs.append((i, pos_to_idx[(r, cc)], r, c, cc))
                break
        # Down
        for rr in range(r + 1, puzzle.height):
            if (rr, c) in pos_to_idx:
                v_segs.append((i, pos_to_idx[(rr, c)], c, r, rr))
                break

    model = cp_model.CpModel()
    all_segs = []  # (u, v, b_var, used_var)
    incident = defaultdict(list)

    h_vars = []
    for idx, (u, v, r, c1, c2) in enumerate(h_segs):
        b = model.new_int_var(0, 2, f"hb_{idx}")
        used = model.new_bool_var(f"hu_{idx}")
        model.add(b >= 1).only_enforce_if(used)
        model.add(b == 0).only_enforce_if(used.negated())
        all_segs.append((u, v, b, used))
        h_vars.append((r, c1, c2, used))
        incident[u].append((v, b, used))
        incident[v].append((u, b, used))

    v_vars = []
    for idx, (u, v, c, r1, r2) in enumerate(v_segs):
        b = model.new_int_var(0, 2, f"vb_{idx}")
        used = model.new_bool_var(f"vu_{idx}")
        model.add(b >= 1).only_enforce_if(used)
        model.add(b == 0).only_enforce_if(used.negated())
        all_segs.append((u, v, b, used))
        v_vars.append((c, r1, r2, used))
        incident[u].append((v, b, used))
        incident[v].append((u, b, used))

    # 1. Island bridge counts
    for i, (_, _, clue) in enumerate(islands):
        model.add(sum(b for _, b, _ in incident[i]) == clue)

    # 2. Non-crossing
    for r, c1, c2, hu in h_vars:
        for c, r1, r2, vu in v_vars:
            if c1 < c < c2 and r1 < r < r2:
                model.add(hu + vu <= 1)

    # 3. Single connected component via spanning-tree levels rooted at island 0
    if k > 1:
        level = [model.new_int_var(0, 0, "lv_0")] + [
            model.new_int_var(1, k - 1, f"lv_{i}") for i in range(1, k)
        ]
        for i in range(1, k):
            parents = []
            for j, _, used in incident[i]:
                p = model.new_bool_var(f"par_{i}_{j}")
                model.add_implication(p, used)
                model.add(level[i] >= level[j] + 1).only_enforce_if(p)
                parents.append(p)
            model.add(sum(parents) == 1)

    var_map = {idx: b for idx, (_, _, b, _) in enumerate(all_segs)}
    raw = solve_cp_model(model, var_map)
    if raw is None:
        return None
    result = {}
    for idx, (u, v, _, _) in enumerate(all_segs):
        cnt = raw[idx]
        if cnt > 0:
            p1 = (islands[u][0], islands[u][1])
            p2 = (islands[v][0], islands[v][1])
            result[(p1, p2)] = cnt
    return result


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.SEVEN_BY_SEVEN)
    print_banner("Attempting to solve 7x7 Hashi")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        print(f"Found {len(sol)} active bridge segments ({sum(sol.values())} total bridges)")


if __name__ == "__main__":
    main()
