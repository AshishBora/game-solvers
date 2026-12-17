from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from binairo_plus.python_constraint_binairo_plus import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)
from common.grid import get_cell_id


class TestBinairoPlusSolver(unittest.TestCase):
    """Tests for Binairo+ CP-SAT solver."""

    def test_6x6(self):
        puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
        sol = solve(puzzle, SolverVersion.V1)
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        grid = [[sol[get_cell_id(r, c)] for c in range(W)] for r in range(H)]

        for r in range(H):
            self.assertEqual(sum(grid[r]), W // 2)
        for c in range(W):
            self.assertEqual(sum(grid[r][c] for r in range(H)), H // 2)
        for r in range(H):
            for c in range(W - 2):
                self.assertIn(grid[r][c] + grid[r][c + 1] + grid[r][c + 2], (1, 2))
        for r in range(H - 2):
            for c in range(W):
                self.assertIn(grid[r][c] + grid[r + 1][c] + grid[r + 2][c], (1, 2))

        for (r1, c1), (r2, c2) in puzzle.eq_edges:
            self.assertEqual(grid[r1][c1], grid[r2][c2])
        for (r1, c1), (r2, c2) in puzzle.ne_edges:
            self.assertNotEqual(grid[r1][c1], grid[r2][c2])


if __name__ == "__main__":
    unittest.main()
