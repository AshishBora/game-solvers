from collections import deque
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from kurodoko.python_constraint_kurodoko import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestKurodokoSolver(unittest.TestCase):
    """Tests for Kurodoko CP-SAT solver."""

    def _assert_valid_kurodoko(self, puzzle, sol):
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        black = {(r, c) for r in range(H) for c in range(W) if sol[get_cell_id(r, c)] == 1}
        white = [(r, c) for r in range(H) for c in range(W) if (r, c) not in black]

        for r, c in black:
            self.assertEqual(puzzle.grid[r][c], 0)
            for dr, dc in ((1, 0), (0, 1)):
                self.assertNotIn((r + dr, c + dc), black)

        for r in range(H):
            for c in range(W):
                if puzzle.grid[r][c] > 0:
                    vis = 1
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        t = 1
                        while 0 <= r + t * dr < H and 0 <= c + t * dc < W and (r + t * dr, c + t * dc) not in black:
                            vis += 1
                            t += 1
                    self.assertEqual(vis, puzzle.grid[r][c])

        # White connectivity
        white_set = set(white)
        visited = {white[0]}
        q = deque([white[0]])
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nxt = (r + dr, c + dc)
                if nxt in white_set and nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)
        self.assertEqual(len(visited), len(white_set))

    def test_5x5(self):
        puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
        sol = solve(puzzle, SolverVersion.V1)
        self._assert_valid_kurodoko(puzzle, sol)


if __name__ == "__main__":
    unittest.main()
