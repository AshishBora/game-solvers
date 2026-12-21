"""Color Nonogram puzzle solver using OR-Tools CP-SAT (`add_automaton`)."""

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
    FIVE_BY_FIVE_COLOR = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT (add_automaton)


class ColorNonogramPuzzle:
    """Color Nonogram puzzle: `row_clues` and `col_clues` are lists of `(length, color_id)`."""

    def __init__(self, row_clues, col_clues, palette=None):
        self.row_clues = [[tuple(pair) for pair in line] for line in row_clues]
        self.col_clues = [[tuple(pair) for pair in line] for line in col_clues]
        self.height = len(self.row_clues)
        self.width = len(self.col_clues)
        self.palette = palette or {}
        colors = {c for line in self.row_clues + self.col_clues for _, c in line}
        self.num_colors = max(colors, default=0)

    @classmethod
    def from_dict(cls, data):
        return cls(
            row_clues=data["row_clues"],
            col_clues=data["col_clues"],
            palette=data.get("palette"),
        )

    def pretty_print(self):
        print(f"Color Nonogram {self.height}x{self.width} ({self.num_colors} colors)")


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE_COLOR:
        return ColorNonogramPuzzle(
            row_clues=[
                [(1, 1), (1, 1), (1, 2)],
                [(3, 1), (2, 2)],
                [(2, 1), (1, 2)],
                [(2, 2)],
                [(1, 2)],
            ],
            col_clues=[
                [(2, 1)],
                [(2, 1)],
                [(3, 1), (2, 2)],
                [(3, 2)],
                [(2, 2)],
            ],
        )
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def _build_color_line_automaton(clues):
    """Build `(initial_state, final_states, transitions)` DFA for a Color Nonogram line."""
    transitions = []
    # State 0: initial blank-absorbing state before run 0
    cur_start = 0
    next_state = 1

    for idx, (length, color) in enumerate(clues):
        transitions.append((cur_start, 0, cur_start))
        prev = cur_start
        for _ in range(length):
            st = next_state
            next_state += 1
            transitions.append((prev, color, st))
            prev = st

        if idx < len(clues) - 1:
            next_start = next_state
            next_state += 1
            # Can always transition to next_start via blank (0)
            transitions.append((prev, 0, next_start))
            # If next run has a different color, can also touch directly (0 blanks)
            next_len, next_color = clues[idx + 1]
            if next_color != color:
                first_next = next_state
                # We will allocate first_next as the first state of run idx+1
                transitions.append((prev, next_color, first_next))
            cur_start = next_start
        else:
            # Final run: absorb trailing blanks
            transitions.append((prev, 0, prev))
            return 0, [prev], transitions

    return 0, [0], transitions


def solve_cpsat(puzzle):
    """Solve Color Nonogram using OR-Tools CP-SAT `add_automaton`."""
    H, W, K = puzzle.height, puzzle.width, puzzle.num_colors
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_int_var(0, K, get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    for r, clues in enumerate(puzzle.row_clues):
        line = [x[get_cell_id(r, c)] for c in range(W)]
        if not clues:
            for v in line:
                model.add(v == 0)
        else:
            init_s, final_s, trans = _build_color_line_automaton(clues)
            model.add_automaton(line, init_s, final_s, trans)

    for c, clues in enumerate(puzzle.col_clues):
        line = [x[get_cell_id(r, c)] for r in range(H)]
        if not clues:
            for v in line:
                model.add(v == 0)
        else:
            init_s, final_s, trans = _build_color_line_automaton(clues)
            model.add_automaton(line, init_s, final_s, trans)

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE_COLOR)
    print_banner("Attempting to solve 5x5 Color Nonogram")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join(str(sol[get_cell_id(r, c)]) if sol[get_cell_id(r, c)] > 0 else "." for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
