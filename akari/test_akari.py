from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from akari.python_constraint_akari import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestAkariSolverRegression(unittest.TestCase):
    """Regression tests ensuring newer solver versions match V1 on 10x10."""

    @classmethod
    def setUpClass(cls):
        cls.puzzle = get_puzzle(PuzzleVersion.TEN_BY_TEN)
        cls.v1_solution = solve(cls.puzzle, SolverVersion.V1)
        assert cls.v1_solution is not None

    def test_v3_matches_v1_on_10x10(self):
        v3_solution = solve(self.puzzle, SolverVersion.V3)
        self.assertEqual(v3_solution, self.v1_solution)

    def test_v4_matches_v1_on_10x10(self):
        v4_solution = solve(self.puzzle, SolverVersion.V4)
        self.assertEqual(v4_solution, self.v1_solution)

    def test_v5_matches_v1_on_10x10(self):
        v5_solution = solve(self.puzzle, SolverVersion.V5)
        self.assertEqual(v5_solution, self.v1_solution)


if __name__ == "__main__":
    unittest.main()
