from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from sudoku.python_constraint_sudoku import (
    KillerSudokuPuzzle,
    SolverVersion,
    get_killer_sudoku_puzzle,
    get_puzzle,
    solve,
)


class TestSudokuSolver(unittest.TestCase):
    """Tests for standard 9x9 Sudoku and Killer Sudoku."""

    def _assert_valid_sudoku(self, puzzle, solution):
        self.assertIsNotNone(solution)
        expected = set(range(1, 10))
        for i in range(9):
            self.assertEqual({solution[get_cell_id(i, j)] for j in range(9)}, expected)
        for j in range(9):
            self.assertEqual({solution[get_cell_id(i, j)] for i in range(9)}, expected)
        for bi in range(0, 9, 3):
            for bj in range(0, 9, 3):
                box = {
                    solution[get_cell_id(x, y)]
                    for x in range(bi, bi + 3)
                    for y in range(bj, bj + 3)
                }
                self.assertEqual(box, expected)
        for i in range(9):
            for j in range(9):
                if puzzle.A[i][j]:
                    self.assertEqual(solution[get_cell_id(i, j)], puzzle.A[i][j])
        if isinstance(puzzle, KillerSudokuPuzzle):
            for cage_sum, cage_cells in puzzle.cages:
                self.assertEqual(
                    sum(solution[get_cell_id(i, j)] for i, j in cage_cells),
                    cage_sum,
                )

    def test_standard_sudoku_v1(self):
        puzzle = get_puzzle()
        solution = solve(puzzle, SolverVersion.V1)
        self._assert_valid_sudoku(puzzle, solution)

    def test_standard_sudoku_v2_cpsat(self):
        puzzle = get_puzzle()
        v1_solution = solve(puzzle, SolverVersion.V1)
        v2_solution = solve(puzzle, SolverVersion.V2)
        self._assert_valid_sudoku(puzzle, v2_solution)
        self.assertEqual(v2_solution, v1_solution)

    def test_killer_sudoku_v1(self):
        puzzle = get_killer_sudoku_puzzle()
        solution = solve(puzzle, SolverVersion.V1)
        self._assert_valid_sudoku(puzzle, solution)

    def test_killer_sudoku_v2_cpsat(self):
        puzzle = get_killer_sudoku_puzzle()
        v1_solution = solve(puzzle, SolverVersion.V1)
        v2_solution = solve(puzzle, SolverVersion.V2)
        self._assert_valid_sudoku(puzzle, v2_solution)
        self.assertEqual(v2_solution, v1_solution)


if __name__ == "__main__":
    unittest.main()
