from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from norinori.python_constraint_norinori import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestNorinoriSolver(unittest.TestCase):
    """Tests for Norinori CP-SAT solver."""

    def test_6x6(self):
        puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
        sol = solve(puzzle, SolverVersion.V1)
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        shaded = {(r, c) for r in range(H) for c in range(W) if sol[get_cell_id(r, c)] == 1}

        regions = {}
        for r in range(H):
            for c in range(W):
                regions.setdefault(puzzle.areas[r][c], []).append((r, c))

        for cells in regions.values():
            self.assertEqual(sum((r, c) in shaded for r, c in cells), 2)

        for r, c in shaded:
            adj = sum(
                (r + dr, c + dc) in shaded
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
            )
            self.assertEqual(adj, 1)


if __name__ == "__main__":
    unittest.main()
