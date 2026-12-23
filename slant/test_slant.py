from collections import deque
import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from slant.python_constraint_slant import (
    PuzzleVersion,
    SlantPuzzle,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestSlantSolver(unittest.TestCase):
    """Tests for Slant CP-SAT solver."""

    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        adj = {(vr, vc): [] for vr in range(H + 1) for vc in range(W + 1)}
        for r in range(H):
            for c in range(W):
                if sol[get_cell_id(r, c)] == 0:
                    a, b = (r, c), (r + 1, c + 1)
                else:
                    a, b = (r, c + 1), (r + 1, c)
                adj[a].append(b)
                adj[b].append(a)

        # Vertex clues
        for vr in range(H + 1):
            for vc in range(W + 1):
                clue = puzzle.clues[vr][vc]
                if clue >= 0:
                    self.assertEqual(len(adj[(vr, vc)]), clue)

        # No loops: the diagonal graph is a forest (edges == vertices - components)
        seen = set()
        components = 0
        for v in adj:
            if v in seen:
                continue
            components += 1
            q = deque([v])
            seen.add(v)
            while q:
                cur = q.popleft()
                for nxt in adj[cur]:
                    if nxt not in seen:
                        seen.add(nxt)
                        q.append(nxt)
        self.assertEqual(H * W, len(adj) - components)

    def test_5x5(self):
        puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
        self._assert_valid(puzzle, solve(puzzle, SolverVersion.V1))

    def test_scraped_puzzles(self):
        data_path = Path(__file__).resolve().parent / "data" / "puzzles.json"
        if not data_path.exists():
            self.skipTest("Scraped puzzles.json not present")
        for bucket, items in json.loads(data_path.read_text()).items():
            for item in items:
                with self.subTest(bucket=bucket):
                    puzzle = SlantPuzzle.from_task(item["task"], item["width"], item["height"])
                    self._assert_valid(puzzle, solve(puzzle, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
