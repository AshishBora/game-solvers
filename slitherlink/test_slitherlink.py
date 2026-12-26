from collections import defaultdict
import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from slitherlink.python_constraint_slitherlink import (
    PuzzleVersion,
    SlitherlinkPuzzle,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestSlitherlinkSolver(unittest.TestCase):
    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        h, v = sol["h"], sol["v"]
        for r in range(puzzle.height):
            for c in range(puzzle.width):
                clue = puzzle.clues[r][c]
                if clue >= 0:
                    cnt = ((r, c) in h) + ((r + 1, c) in h) + ((r, c) in v) + ((r, c + 1) in v)
                    self.assertEqual(cnt, clue)
        adj = defaultdict(list)
        for r, c in h:
            adj[(r, c)].append((r, c + 1))
            adj[(r, c + 1)].append((r, c))
        for r, c in v:
            adj[(r, c)].append((r + 1, c))
            adj[(r + 1, c)].append((r, c))
        self.assertGreater(len(adj), 0)
        for u, nbrs in adj.items():
            self.assertEqual(len(nbrs), 2)
        start = next(iter(adj))
        seen = {start}
        stack = [start]
        while stack:
            u = stack.pop()
            for w in adj[u]:
                if w not in seen:
                    seen.add(w)
                    stack.append(w)
        self.assertEqual(len(seen), len(adj))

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
                    p = SlitherlinkPuzzle.from_task(item["task"], item["width"], item["height"])
                    self._assert_valid(p, solve(p, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
