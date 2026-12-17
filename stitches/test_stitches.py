from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from stitches.python_constraint_stitches import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestStitchesSolver(unittest.TestCase):
    """Tests for Stitches CP-SAT solver."""

    def test_5x5(self):
        puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
        sol = solve(puzzle, SolverVersion.V1)
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        holes = [[0] * W for _ in range(H)]
        pair_counts = {}

        for r, c in sol["h"]:
            b1, b2 = puzzle.areas[r][c], puzzle.areas[r][c + 1]
            self.assertNotEqual(b1, b2)
            holes[r][c] += 1
            holes[r][c + 1] += 1
            pair = (min(b1, b2), max(b1, b2))
            pair_counts[pair] = pair_counts.get(pair, 0) + 1

        for r, c in sol["v"]:
            b1, b2 = puzzle.areas[r][c], puzzle.areas[r + 1][c]
            self.assertNotEqual(b1, b2)
            holes[r][c] += 1
            holes[r + 1][c] += 1
            pair = (min(b1, b2), max(b1, b2))
            pair_counts[pair] = pair_counts.get(pair, 0) + 1

        for r in range(H):
            for c in range(W):
                self.assertIn(holes[r][c], (0, 1))
            self.assertEqual(sum(holes[r]), puzzle.row_clues[r])
        for c in range(W):
            self.assertEqual(sum(holes[r][c] for r in range(H)), puzzle.col_clues[c])
        for cnt in pair_counts.values():
            self.assertEqual(cnt, puzzle.stitches_per_pair)


if __name__ == "__main__":
    unittest.main()
