from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from lollipops.python_constraint_lollipops import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestLollipopsSolver(unittest.TestCase):
    """Tests for Lollipops CP-SAT solver."""

    def test_6x6(self):
        puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
        sol = solve(puzzle, SolverVersion.V1)
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        g = [[sol[get_cell_id(r, c)] for c in range(W)] for r in range(H)]

        for r in range(H):
            for c in range(W):
                if puzzle.grid[r][c] > 0:
                    self.assertEqual(g[r][c], puzzle.grid[r][c])
                if g[r][c] == 0:
                    continue
                nbrs = [
                    (r + dr, c + dc)
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
                    if 0 <= r + dr < H and 0 <= c + dc < W and g[r + dr][c + dc] > 0
                ]
                self.assertEqual(len(nbrs), 1)
                nr, nc = nbrs[0]
                if g[r][c] == 1:
                    self.assertEqual(g[nr][nc], 3 if nr == r else 2)
                elif g[r][c] == 3:
                    self.assertEqual(nr, r)
                    self.assertEqual(g[nr][nc], 1)
                elif g[r][c] == 2:
                    self.assertEqual(nc, c)
                    self.assertEqual(g[nr][nc], 1)

        # Separation check
        for r in range(H):
            seq = [g[r][c] for c in range(W) if g[r][c] > 0]
            for a, b in zip(seq, seq[1:]):
                self.assertNotEqual(a, b)
        for c in range(W):
            seq = [g[r][c] for r in range(H) if g[r][c] > 0]
            for a, b in zip(seq, seq[1:]):
                self.assertNotEqual(a, b)


if __name__ == "__main__":
    unittest.main()
