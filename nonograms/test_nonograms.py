from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from nonograms.python_constraint_nonograms import (
    NonogramPuzzle,
    SolverVersion,
    _extract_runs,
    get_sample_5x5_puzzle,
    solve,
)


class TestNonogramSolver(unittest.TestCase):
    """Tests for Nonogram V1 (python-constraint2) and V2 (CP-SAT automaton)."""

    def _assert_valid_nonogram(self, puzzle, solution):
        self.assertIsNotNone(solution)
        for i, clue in enumerate(puzzle.row_clues):
            row = [solution[get_cell_id(i, j)] for j in range(puzzle.width)]
            self.assertEqual(_extract_runs(row), clue, f"Row {i} mismatch")
        for j, clue in enumerate(puzzle.col_clues):
            col = [solution[get_cell_id(i, j)] for i in range(puzzle.height)]
            self.assertEqual(_extract_runs(col), clue, f"Col {j} mismatch")

    def test_5x5_v1_and_v2(self):
        puzzle = get_sample_5x5_puzzle()
        sol_v1 = solve(puzzle, SolverVersion.V1)
        sol_v2 = solve(puzzle, SolverVersion.V2)
        self._assert_valid_nonogram(puzzle, sol_v1)
        self._assert_valid_nonogram(puzzle, sol_v2)
        self.assertEqual(sol_v1, sol_v2)

    def test_10x10_v2(self):
        puzzle = NonogramPuzzle.from_task(
            "8/5/4/5/4/4.1/4.3/1.3/3.2/3/4.2/7/7.2/7/4/3/2.1/1.3/1.2/1.3",
            width=10,
            height=10,
        )
        sol = solve(puzzle, SolverVersion.V2)
        self._assert_valid_nonogram(puzzle, sol)

    def test_rectangular_and_empty_clue(self):
        # 2x3 grid:
        # # . #
        # . . .
        puzzle = NonogramPuzzle.from_task("1/0/1/1.1/0", width=3, height=2)
        sol_v1 = solve(puzzle, SolverVersion.V1)
        sol_v2 = solve(puzzle, SolverVersion.V2)
        self._assert_valid_nonogram(puzzle, sol_v1)
        self._assert_valid_nonogram(puzzle, sol_v2)
        self.assertEqual(sol_v1, sol_v2)


if __name__ == "__main__":
    unittest.main()
