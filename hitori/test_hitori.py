from collections import deque
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from hitori.python_constraint_hitori import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestHitoriSolver(unittest.TestCase):
    """Tests for Hitori CP-SAT solver."""

    def test_5x5(self):
        puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
        sol = solve(puzzle, SolverVersion.V1)
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        shaded = {(r, c) for r in range(H) for c in range(W) if sol[get_cell_id(r, c)] == 1}
        unshaded = [(r, c) for r in range(H) for c in range(W) if (r, c) not in shaded]

        # 1. No duplicate unshaded numbers in any row or column
        for r in range(H):
            vals = [puzzle.grid[r][c] for c in range(W) if (r, c) not in shaded]
            self.assertEqual(len(vals), len(set(vals)))
        for c in range(W):
            vals = [puzzle.grid[r][c] for r in range(H) if (r, c) not in shaded]
            self.assertEqual(len(vals), len(set(vals)))

        # 2. No two shaded cells orthogonally adjacent
        for r, c in shaded:
            for dr, dc in ((1, 0), (0, 1)):
                self.assertNotIn((r + dr, c + dc), shaded)

        # 3. Single connected component of unshaded cells
        unshaded_set = set(unshaded)
        visited = {unshaded[0]}
        q = deque([unshaded[0]])
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nxt = (r + dr, c + dc)
                if nxt in unshaded_set and nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)
        self.assertEqual(len(visited), len(unshaded_set))


if __name__ == "__main__":
    unittest.main()
