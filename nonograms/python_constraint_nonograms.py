from enum import Enum
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from constraint import Problem
from ortools.sat.python import cp_model

from common.cpsat import solve_cp_model
from common.grid import get_cell_id, print_banner


class PuzzleVersion(Enum):
    FIVE_BY_FIVE = 1
    TEN_BY_TEN = 2


class SolverVersion(Enum):
    V1 = 1  # python-constraint2
    V2 = 2  # OR-Tools CP-SAT (add_automaton)


def _parse_clue_str(clue_str):
    """Parse a dot-separated clue string like '3.1' or '0' into a tuple of positive ints."""
    parts = [int(p) for p in clue_str.strip().split(".") if p.strip()]
    return tuple(p for p in parts if p > 0)


def _extract_runs(line):
    """Return tuple of consecutive 1-run lengths in a binary sequence."""
    runs = []
    cur = 0
    for val in line:
        if val:
            cur += 1
        elif cur:
            runs.append(cur)
            cur = 0
    if cur:
        runs.append(cur)
    return tuple(runs)


class NonogramPuzzle:
    """Nonogram puzzle defined by row and column run-length clues."""

    def __init__(self, row_clues, col_clues):
        self.row_clues = [tuple(c for c in r if c > 0) for r in row_clues]
        self.col_clues = [tuple(c for c in c_list if c > 0) for c_list in col_clues]
        self.height = len(self.row_clues)
        self.width = len(self.col_clues)

    @classmethod
    def from_task(cls, task, width, height):
        """Parse puzzle-nonograms.com task string (width col clues, then height row clues)."""
        parts = task.strip().split("/")
        if len(parts) != width + height:
            raise ValueError(
                f"Expected {width + height} clue lines, got {len(parts)}"
            )
        col_clues = [_parse_clue_str(p) for p in parts[:width]]
        row_clues = [_parse_clue_str(p) for p in parts[width:]]
        return cls(row_clues=row_clues, col_clues=col_clues)

    def format_solution(self, solution):
        """Render a `{cid: 0|1}` solution dict as an ASCII grid."""
        lines = []
        for i in range(self.height):
            row = [
                "#" if solution[get_cell_id(i, j)] == 1 else "."
                for j in range(self.width)
            ]
            lines.append(" ".join(row))
        return "\n".join(lines)


def get_sample_5x5_puzzle():
    """Return a 5x5 Nonogram downloaded from puzzle-nonograms.com."""
    return NonogramPuzzle.from_task("2/2/3/4/1.1/2/3/3/2.2/1", width=5, height=5)


def get_puzzle(puzzle_version):
    """Return a sample NonogramPuzzle for the given `PuzzleVersion`."""
    if puzzle_version == PuzzleVersion.FIVE_BY_FIVE:
        return get_sample_5x5_puzzle()
    if puzzle_version == PuzzleVersion.TEN_BY_TEN:
        return NonogramPuzzle.from_task(
            "8/5/4/5/4/4.1/4.3/1.3/3.2/3/4.2/7/7.2/7/4/3/2.1/1.3/1.2/1.3",
            width=10,
            height=10,
        )
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_python_constraint(puzzle):
    """Solve Nonogram using python-constraint2."""
    problem = Problem()
    for i in range(puzzle.height):
        for j in range(puzzle.width):
            problem.addVariable(get_cell_id(i, j), [0, 1])

    for i, clue in enumerate(puzzle.row_clues):
        row_vars = [get_cell_id(i, j) for j in range(puzzle.width)]
        problem.addConstraint(
            lambda *vals, target=clue: _extract_runs(vals) == target,
            row_vars,
        )

    for j, clue in enumerate(puzzle.col_clues):
        col_vars = [get_cell_id(i, j) for i in range(puzzle.height)]
        problem.addConstraint(
            lambda *vals, target=clue: _extract_runs(vals) == target,
            col_vars,
        )

    return problem.getSolution()


def _add_line_automaton(model, line_vars, clue):
    """Constrain `line_vars` (0/1 BoolVars) to match `clue` run lengths via DFA."""
    if not clue:
        for var in line_vars:
            model.add(var == 0)
        return

    transitions = []
    state = 0
    starting_state = 0
    for idx, run_len in enumerate(clue):
        ready_state = state
        transitions.append((ready_state, 0, ready_state))
        for step in range(run_len):
            next_state = state + 1
            transitions.append((state, 1, next_state))
            state = next_state
        if idx < len(clue) - 1:
            # Mandatory single-zero gap before the next block's ready state.
            gap_state = state + 1
            transitions.append((state, 0, gap_state))
            state = gap_state
        else:
            # Trailing zeros allowed after the final block.
            transitions.append((state, 0, state))

    model.add_automaton(line_vars, starting_state, [state], transitions)


def solve_cpsat(puzzle):
    """Solve Nonogram using OR-Tools CP-SAT with per-line DFA constraints."""
    model = cp_model.CpModel()
    cell_vars = {
        get_cell_id(i, j): model.new_bool_var(get_cell_id(i, j))
        for i in range(puzzle.height)
        for j in range(puzzle.width)
    }

    for i, clue in enumerate(puzzle.row_clues):
        row_vars = [cell_vars[get_cell_id(i, j)] for j in range(puzzle.width)]
        _add_line_automaton(model, row_vars, clue)

    for j, clue in enumerate(puzzle.col_clues):
        col_vars = [cell_vars[get_cell_id(i, j)] for i in range(puzzle.height)]
        _add_line_automaton(model, col_vars, clue)

    return solve_cp_model(model, cell_vars)


def solve(puzzle, solver_version=SolverVersion.V2):
    """Solve `puzzle` using the requested `SolverVersion`."""
    if solver_version == SolverVersion.V1:
        return solve_python_constraint(puzzle)
    if solver_version == SolverVersion.V2:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_sample_5x5_puzzle()
    print_banner("Attempting to solve 5x5 Nonogram")
    print("Row clues:", puzzle.row_clues)
    print("Col clues:", puzzle.col_clues)
    solution = solve(puzzle, SolverVersion.V2)
    print_banner("Solution found")
    if solution is None:
        print("No solution found.")
    else:
        print(puzzle.format_solution(solution))


if __name__ == "__main__":
    main()
