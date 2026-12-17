from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from binairo.python_constraint_binairo import (
    BinairoPuzzle,
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)
from common.grid import get_cell_id


class TestBinairoSolver(unittest.TestCase):
    """Tests for Binairo CP-SAT solver."""

    def _assert_valid_binairo(self, puzzle, sol):
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        grid = [[sol[get_cell_id(r, c)] for c in range(W)] for r in range(H)]

        for r in range(H):
            for c in range(W):
                self.assertIn(grid[r][c], (0, 1))
                if puzzle.grid[r][c] in (0, 1):
                    self.assertEqual(grid[r][c], puzzle.grid[r][c])

        # Equal 0s and 1s
        for r in range(H):
            self.assertEqual(sum(grid[r]), W // 2)
        for c in range(W):
            self.assertEqual(sum(grid[r][c] for r in range(H)), H // 2)

        # No 3 adjacent identical
        for r in range(H):
            for c in range(W - 2):
                self.assertIn(grid[r][c] + grid[r][c + 1] + grid[r][c + 2], (1, 2))
        for r in range(H - 2):
            for c in range(W):
                self.assertIn(grid[r][c] + grid[r + 1][c] + grid[r + 2][c], (1, 2))

        # Unique rows & columns
        self.assertEqual(len({tuple(row) for row in grid}), H)
        cols = [tuple(grid[r][c] for r in range(H)) for c in range(W)]
        self.assertEqual(len(set(cols)), W)

    def test_6x6(self):
        puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
        sol = solve(puzzle, SolverVersion.V1)
        self._assert_valid_binairo(puzzle, sol)

    def test_6x6_alt(self):
        puzzle = get_puzzle(PuzzleVersion.EIGHT_BY_EIGHT)
        sol = solve(puzzle, SolverVersion.V1)
        self._assert_valid_binairo(puzzle, sol)


if __name__ == "__main__":
    unittest.main()