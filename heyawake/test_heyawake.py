import json
from collections import deque
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from heyawake.python_constraint_heyawake import (
    HeyawakePuzzle,
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestHeyawakeSolver(unittest.TestCase):
    """Tests for Heyawake CP-SAT solver."""

    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        black = {(r, c) for r in range(H) for c in range(W) if sol[get_cell_id(r, c)] == 1}

        # Room clues
        for clue, r0, c0, rh, rw in puzzle.rooms:
            if clue >= 0:
                cnt = sum((r, c) in black for r in range(r0, r0 + rh) for c in range(c0, c0 + rw))
                self.assertEqual(cnt, clue)

        # No adjacent black cells
        for r, c in black:
            self.assertNotIn((r + 1, c), black)
            self.assertNotIn((r, c + 1), black)

        # White cells are connected
        white = {(r, c) for r in range(H) for c in range(W)} - black
        start = next(iter(white))
        seen = {start}
        q = deque([start])
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nxt = (r + dr, c + dc)
                if nxt in white and nxt not in seen:
                    seen.add(nxt)
                    q.append(nxt)
        self.assertEqual(seen, white)

        # No straight white line spans three rooms
        def check_line(cells):
            run = []
            for cell in cells:
                if cell in black:
                    run = []
                    continue
                rid = puzzle.room_of[cell[0]][cell[1]]
                if not run or run[-1] != rid:
                    run.append(rid)
                self.assertLessEqual(len(run), 2)

        for r in range(H):
            check_line([(r, c) for c in range(W)])
        for c in range(W):
            check_line([(r, c) for r in range(H)])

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
                    puzzle = HeyawakePuzzle.from_task(item["task"], item["width"], item["height"])
                    self._assert_valid(puzzle, solve(puzzle, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
