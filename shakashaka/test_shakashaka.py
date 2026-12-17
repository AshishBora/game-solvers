from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from shakashaka.python_constraint_shakashaka import (
    CORNER_SECTORS,
    PuzzleVersion,
    SolverVersion,
    VALID_VERTEX_PATTERNS,
    get_puzzle,
    solve,
)


class TestShakashakaSolver(unittest.TestCase):
    """Tests for Shakashaka CP-SAT solver."""

    def test_5x5(self):
        puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
        sol = solve(puzzle, SolverVersion.V1)
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        valid_set = set(VALID_VERTEX_PATTERNS)

        for r in range(H):
            for c in range(W):
                clue = puzzle.grid[r][c]
                if clue >= 0:
                    cnt = sum(
                        1
                        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1))
                        if 0 <= r + dr < H and 0 <= c + dc < W
                        and puzzle.grid[r + dr][c + dc] == -1
                        and sol[get_cell_id(r + dr, c + dc)] > 0
                    )
                    self.assertEqual(cnt, clue)

        def _c(r, c, name):
            if not (0 <= r < H and 0 <= c < W) or puzzle.grid[r][c] != -1:
                return (0, 0)
            return CORNER_SECTORS[sol[get_cell_id(r, c)]][name]

        for vr in range(H + 1):
            for vc in range(W + 1):
                pat = (
                    _c(vr - 1, vc, "sw")
                    + _c(vr, vc, "nw")
                    + _c(vr, vc - 1, "ne")
                    + _c(vr - 1, vc - 1, "se")
                )
                self.assertIn(pat, valid_set)


if __name__ == "__main__":
    unittest.main()
