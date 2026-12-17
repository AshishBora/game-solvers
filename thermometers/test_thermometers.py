from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from thermometers.python_constraint_thermometers import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestThermometersSolver(unittest.TestCase):
    """Tests for Thermometers CP-SAT solver."""

    def test_4x4(self):
        puzzle = get_puzzle(PuzzleVersion.FOUR_BY_FOUR)
        sol = solve(puzzle, SolverVersion.V1)
        self.assertIsNotNone(sol)
        for r, target in enumerate(puzzle.row_clues):
            self.assertEqual(sum(sol[get_cell_id(r, c)] for c in range(puzzle.width)), target)
        for c, target in enumerate(puzzle.col_clues):
            self.assertEqual(sum(sol[get_cell_id(r, c)] for r in range(puzzle.height)), target)
        for thermo in puzzle.thermos:
            vals = [sol[get_cell_id(r, c)] for r, c in thermo]
            self.assertEqual(vals, sorted(vals, reverse=True))


if __name__ == "__main__":
    unittest.main()
