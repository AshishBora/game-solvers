import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from kakuro.python_constraint_kakuro import (
    KakuroPuzzle,
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestKakuroSolver(unittest.TestCase):
    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        for r, c in puzzle.playable:
            v = sol[get_cell_id(r, c)]
            self.assertIn(v, range(1, 10))
        for target, cells in puzzle.runs:
            vals = [sol[get_cell_id(r, c)] for r, c in cells]
            self.assertEqual(sum(vals), target)
            self.assertEqual(len(set(vals)), len(vals))

    def test_8x8(self):
        p = get_puzzle(PuzzleVersion.EIGHT_BY_EIGHT)
        self._assert_valid(p, solve(p, SolverVersion.V1))

    def test_scraped_puzzles(self):
        data_path = Path(__file__).resolve().parent / "data" / "puzzles.json"
        if not data_path.exists():
            self.skipTest("Scraped puzzles.json not present")
        for bucket, items in json.loads(data_path.read_text()).items():
            for item in items:
                with self.subTest(bucket=bucket):
                    p = KakuroPuzzle.from_task(item["task"], item["width"], item["height"])
                    self._assert_valid(p, solve(p, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
