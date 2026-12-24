from collections import deque
import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from tapa.python_constraint_tapa import (
    CYCLIC_8,
    PuzzleVersion,
    SolverVersion,
    TapaPuzzle,
    _cyclic_runs,
    get_puzzle,
    solve,
)


class TestTapaSolver(unittest.TestCase):
    """Tests for Tapa CP-SAT solver."""

    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        black = {(r, c) for r in range(H) for c in range(W) if sol[get_cell_id(r, c)] == 1}
        self.assertTrue(black)

        for r in range(H):
            for c in range(W):
                clue = puzzle.clues[r][c]
                if clue is not None:
                    self.assertNotIn((r, c), black)
                    bits = tuple(
                        1 if (r + dr, c + dc) in black else 0
                        for dr, dc in CYCLIC_8
                    )
                    self.assertEqual(_cyclic_runs(bits), clue)

        for r in range(H - 1):
            for c in range(W - 1):
                cnt = sum((r + dr, c + dc) in black for dr in (0, 1) for dc in (0, 1))
                self.assertLessEqual(cnt, 3)

        start = next(iter(black))
        seen = {start}
        q = deque([start])
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nxt = (r + dr, c + dc)
                if nxt in black and nxt not in seen:
                    seen.add(nxt)
                    q.append(nxt)
        self.assertEqual(seen, black)

    def test_6x6(self):
        puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
        self._assert_valid(puzzle, solve(puzzle, SolverVersion.V1))

    def test_scraped_puzzles(self):
        data_path = Path(__file__).resolve().parent / "data" / "puzzles.json"
        if not data_path.exists():
            self.skipTest("Scraped puzzles.json not present")
        for bucket, items in json.loads(data_path.read_text()).items():
            for item in items:
                with self.subTest(bucket=bucket):
                    puzzle = TapaPuzzle.from_task(item["task"], item["width"], item["height"])
                    self._assert_valid(puzzle, solve(puzzle, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
