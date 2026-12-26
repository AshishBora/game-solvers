from collections import defaultdict
import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from hashi.python_constraint_hashi import (
    HashiPuzzle,
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestHashiSolver(unittest.TestCase):
    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        deg = defaultdict(int)
        adj = defaultdict(list)
        h_segs, v_segs = [], []
        for (p1, p2), cnt in sol.items():
            self.assertIn(cnt, (1, 2))
            deg[p1] += cnt
            deg[p2] += cnt
            adj[p1].append(p2)
            adj[p2].append(p1)
            (r1, c1), (r2, c2) = p1, p2
            if r1 == r2:
                h_segs.append((r1, min(c1, c2), max(c1, c2)))
            else:
                self.assertEqual(c1, c2)
                v_segs.append((c1, min(r1, r2), max(r1, r2)))
        for r, c, clue in puzzle.islands:
            self.assertEqual(deg[(r, c)], clue)
        for r, c1, c2 in h_segs:
            for c, r1, r2 in v_segs:
                self.assertFalse(c1 < c < c2 and r1 < r < r2)
        if puzzle.islands:
            start = (puzzle.islands[0][0], puzzle.islands[0][1])
            seen = {start}
            stack = [start]
            while stack:
                u = stack.pop()
                for w in adj[u]:
                    if w not in seen:
                        seen.add(w)
                        stack.append(w)
            self.assertEqual(len(seen), len(puzzle.islands))

    def test_7x7(self):
        p = get_puzzle(PuzzleVersion.SEVEN_BY_SEVEN)
        self._assert_valid(p, solve(p, SolverVersion.V1))

    def test_scraped_puzzles(self):
        data_path = Path(__file__).resolve().parent / "data" / "puzzles.json"
        if not data_path.exists():
            self.skipTest("Scraped puzzles.json not present")
        for bucket, items in json.loads(data_path.read_text()).items():
            for item in items:
                with self.subTest(bucket=bucket):
                    p = HashiPuzzle.from_task(item["task"], item["width"], item["height"])
                    self._assert_valid(p, solve(p, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
