from collections import deque
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from yinyang.python_constraint_yinyang import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestYinYangSolver(unittest.TestCase):
    """Tests for Yin-Yang CP-SAT solver."""

    def _assert_connected(self, cells):
        self.assertTrue(cells)
        cell_set = set(cells)
        start = next(iter(cell_set))
        visited = {start}
        q = deque([start])
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nxt = (r + dr, c + dc)
                if nxt in cell_set and nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)
        self.assertEqual(len(visited), len(cell_set))

    def test_6x6(self):
        puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
        sol = solve(puzzle, SolverVersion.V1)
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        grid = [[sol[get_cell_id(r, c)] for c in range(W)] for r in range(H)]

        for r in range(H):
            for c in range(W):
                if puzzle.grid[r][c] in (0, 1):
                    self.assertEqual(grid[r][c], puzzle.grid[r][c])

        for r in range(H - 1):
            for c in range(W - 1):
                s = grid[r][c] + grid[r + 1][c] + grid[r][c + 1] + grid[r + 1][c + 1]
                self.assertIn(s, (1, 2, 3))

        black = [(r, c) for r in range(H) for c in range(W) if grid[r][c] == 1]
        white = [(r, c) for r in range(H) for c in range(W) if grid[r][c] == 0]
        self._assert_connected(black)
        self._assert_connected(white)


if __name__ == "__main__":
    unittest.main()
