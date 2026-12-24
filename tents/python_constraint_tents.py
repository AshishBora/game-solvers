"""Tents puzzle solver using OR-Tools CP-SAT."""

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


class TentsPuzzle:
    """Tents puzzle: `trees` (set of `(r, c)`), `col_clues`, `row_clues`."""

    def __init__(self, trees, col_clues, row_clues):
        self.trees = set(trees)
        self.col_clues = list(col_clues)
        self.row_clues = list(row_clues)
        self.width = len(self.col_clues)
        self.height = len(self.row_clues)

    @classmethod
    def from_task(cls, task, width, height):
        parts = task.strip().split(",")
        tree_str = parts[0]
        clues = [int(v) for v in parts[1:]]
        col_clues = clues[:width]
        row_clues = clues[width : width + height]
        gaps = []
        acc = 0
        for ch in tree_str:
            if ch == "z":
                acc += 25
            else:
                acc += 0 if ch == "_" else (ord(ch) - ord("a") + 1)
                gaps.append(acc)
                acc = 0
        idx = gaps[0]
        trees = []
        for g in gaps[1:]:
            trees.append((idx // width, idx % width))
            idx += 1 + g
        if idx != width * height:
            raise ValueError(f"Expected {width * height} cells, decoded {idx}")
        return cls(trees, col_clues, row_clues)

    def pretty_print(self):
        print("Col:", self.col_clues)
        print("Row:", self.row_clues)
        for r in range(self.height):
            print(" ".join("T" if (r, c) in self.trees else "." for c in range(self.width)))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.SIX_BY_SIX:
        return TentsPuzzle.from_task("ebdbi__g,1,1,1,1,2,1,2,0,2,1,1,1", width=6, height=6)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Tents using OR-Tools CP-SAT. Returns `{cid: 0|1}` (1=tent)."""
    H, W = puzzle.height, puzzle.width
    model = cp_model.CpModel()
    t = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    # 1. Trees cannot hold tents; 1-to-1 matching between trees and adjacent tents
    tree_list = sorted(puzzle.trees)
    cell_matches = {(r, c): [] for r in range(H) for c in range(W)}
    for k, (tr, tc) in enumerate(tree_list):
        model.add(t[get_cell_id(tr, tc)] == 0)
        m_vars = []
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = tr + dr, tc + dc
            if 0 <= nr < H and 0 <= nc < W and (nr, nc) not in puzzle.trees:
                mv = model.new_bool_var(f"m_{k}_{nr}_{nc}")
                m_vars.append(mv)
                cell_matches[(nr, nc)].append(mv)
        if not m_vars:
            return None
        model.add(sum(m_vars) == 1)

    for r in range(H):
        for c in range(W):
            if (r, c) in puzzle.trees:
                continue
            ms = cell_matches[(r, c)]
            if not ms:
                model.add(t[get_cell_id(r, c)] == 0)
            else:
                model.add(sum(ms) == t[get_cell_id(r, c)])

    # 2. No two tents touch orthogonally or diagonally
    for r in range(H - 1):
        for c in range(W - 1):
            model.add(
                t[get_cell_id(r, c)]
                + t[get_cell_id(r + 1, c)]
                + t[get_cell_id(r, c + 1)]
                + t[get_cell_id(r + 1, c + 1)]
                <= 1
            )

    # 3. Row & column tent counts
    for r, target in enumerate(puzzle.row_clues):
        model.add(sum(t[get_cell_id(r, c)] for c in range(W)) == target)
    for c, target in enumerate(puzzle.col_clues):
        model.add(sum(t[get_cell_id(r, c)] for r in range(H)) == target)

    return solve_cp_model(model, t)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
    print_banner("Attempting to solve 6x6 Tents")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(
                " ".join(
                    "T" if (r, c) in puzzle.trees else ("^" if sol[get_cell_id(r, c)] == 1 else ".")
                    for c in range(puzzle.width)
                )
            )


if __name__ == "__main__":
    main()
