import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from shikaku.python_constraint_shikaku import (
    PuzzleVersion,
    ShikakuPuzzle,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestShikakuSolver(unittest.TestCase):
    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        covered = set()
        clue_map = {(r, c): a for r, c, a in puzzle.clues}
        self.assertEqual(len(sol), len(puzzle.clues))
        for r1, c1, r2, c2 in sol:
            area = (r2 - r1 + 1) * (c2 - c1 + 1)
            found = []
            for r in range(r1, r2 + 1):
                for c in range(c1, c2 + 1):
                    self.assertNotIn((r, c), covered)
                    covered.add((r, c))
                    if (r, c) in clue_map:
                        found.append(clue_map[(r, c)])
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0], area)
        self.assertEqual(len(covered), puzzle.height * puzzle.width)

    def test_5x5(self):
        p = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
        self._assert_valid(p, solve(p, SolverVersion.V1))

    def test_scraped_puzzles(self):
        data_path = Path(__file__).resolve().parent / "data" / "puzzles.json"
        if not data_path.exists():
            self.skipTest("Scraped puzzles.json not present")
        for bucket, items in json.loads(data_path.read_text()).items():
            for item in items:
                with self.subTest(bucket=bucket):
                    p = ShikakuPuzzle.from_task(item["task"], item["width"], item["height"])
                    self._assert_valid(p, solve(p, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
