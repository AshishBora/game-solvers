from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from minesweeper.python_constraint_minesweeper import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestMinesweeperSolver(unittest.TestCase):
    """Tests for Minesweeper CP-SAT solver."""

    def test_5x5(self):
        puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
        sol = solve(puzzle, SolverVersion.V1)
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        for r in range(H):
            for c in range(W):
                clue = puzzle.grid[r][c]
                if clue >= 0:
                    self.assertEqual(sol[get_cell_id(r, c)], 0)
                    cnt = sum(
                        sol[get_cell_id(r + dr, c + dc)]
                        for dr in (-1, 0, 1)
                        for dc in (-1, 0, 1)
                        if (dr != 0 or dc != 0) and 0 <= r + dr < H and 0 <= c + dc < W
                    )
                    self.assertEqual(cnt, clue)


if __name__ == "__main__":
    unittest.main()
