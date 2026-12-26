import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from dominosa.python_constraint_dominosa import (
    DominosaPuzzle,
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestDominosaSolver(unittest.TestCase):
    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        covered = set()
        pairs = set()
        for (r1, c1), (r2, c2) in sol:
            self.assertEqual(abs(r1 - r2) + abs(c1 - c2), 1)
            self.assertNotIn((r1, c1), covered)
            self.assertNotIn((r2, c2), covered)
            covered.add((r1, c1))
            covered.add((r2, c2))
            p, q = puzzle.grid[r1][c1], puzzle.grid[r2][c2]
            pair = (min(p, q), max(p, q))
            self.assertNotIn(pair, pairs)
            pairs.add(pair)
        self.assertEqual(len(covered), puzzle.height * puzzle.width)
        expected_pairs = (puzzle.max_pip + 1) * (puzzle.max_pip + 2) // 2
        self.assertEqual(len(pairs), expected_pairs)

    def test_4x4(self):
        p = get_puzzle(PuzzleVersion.FOUR_BY_FOUR)
        self._assert_valid(p, solve(p, SolverVersion.V1))

    def test_scraped_puzzles(self):
        data_path = Path(__file__).resolve().parent / "data" / "puzzles.json"
        if not data_path.exists():
            self.skipTest("Scraped puzzles.json not present")
        for bucket, items in json.loads(data_path.read_text()).items():
            for item in items:
                with self.subTest(bucket=bucket):
                    p = DominosaPuzzle.from_task(item["task"])
                    self._assert_valid(p, solve(p, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
