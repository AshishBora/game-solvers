from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from square_jam.python_constraint_square_jam import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestSquareJamSolver(unittest.TestCase):
    """Tests for Square Jam CP-SAT solver."""

    def test_8x8(self):
        puzzle = get_puzzle(PuzzleVersion.EIGHT_BY_EIGHT)
        sol = solve(puzzle, SolverVersion.V1)
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        owner = [[-1] * W for _ in range(H)]

        for idx, (r0, c0, s) in enumerate(sol):
            for r in range(r0, r0 + s):
                for c in range(c0, c0 + s):
                    self.assertEqual(owner[r][c], -1)
                    owner[r][c] = idx
                    if puzzle.grid[r][c] > 0:
                        self.assertEqual(puzzle.grid[r][c], s)

        for r in range(H):
            for c in range(W):
                self.assertNotEqual(owner[r][c], -1)

        # No '+' (4 distinct squares at any interior vertex)
        for vr in range(1, H):
            for vc in range(1, W):
                four = {
                    owner[vr - 1][vc - 1],
                    owner[vr - 1][vc],
                    owner[vr][vc - 1],
                    owner[vr][vc],
                }
                self.assertLess(len(four), 4)


if __name__ == "__main__":
    unittest.main()
