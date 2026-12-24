import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from kakurasu.python_constraint_kakurasu import (
    KakurasuPuzzle,
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestKakurasuSolver(unittest.TestCase):
    """Tests for Kakurasu CP-SAT solver."""

    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        for r, target in enumerate(puzzle.row_clues):
            self.assertEqual(sum((c + 1) * sol[get_cell_id(r, c)] for c in range(W)), target)
        for c, target in enumerate(puzzle.col_clues):
            self.assertEqual(sum((r + 1) * sol[get_cell_id(r, c)] for r in range(H)), target)

    def test_4x4(self):
        puzzle = get_puzzle(PuzzleVersion.FOUR_BY_FOUR)
        self._assert_valid(puzzle, solve(puzzle, SolverVersion.V1))

    def test_scraped_puzzles(self):
        data_path = Path(__file__).resolve().parent / "data" / "puzzles.json"
        if not data_path.exists():
            self.skipTest("Scraped puzzles.json not present")
        for bucket, items in json.loads(data_path.read_text()).items():
            for item in items:
                with self.subTest(bucket=bucket):
                    puzzle = KakurasuPuzzle.from_task(item["task"], item["width"], item["height"])
                    self._assert_valid(puzzle, solve(puzzle, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
