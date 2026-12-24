import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from skyscrapers.python_constraint_skyscrapers import (
    PuzzleVersion,
    SkyscrapersPuzzle,
    SolverVersion,
    get_puzzle,
    solve,
)


def _visible(seq):
    mx = 0
    cnt = 0
    for v in seq:
        if v > mx:
            cnt += 1
            mx = v
    return cnt


class TestSkyscrapersSolver(unittest.TestCase):
    """Tests for Skyscrapers CP-SAT solver."""

    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        N = puzzle.n
        grid = [[sol[get_cell_id(r, c)] for c in range(N)] for r in range(N)]
        expected_set = set(range(1, N + 1))

        for r in range(N):
            self.assertEqual(set(grid[r]), expected_set)
            if puzzle.left[r]:
                self.assertEqual(_visible(grid[r]), puzzle.left[r])
            if puzzle.right[r]:
                self.assertEqual(_visible(reversed(grid[r])), puzzle.right[r])
            for c in range(N):
                if puzzle.locked[r][c]:
                    self.assertEqual(grid[r][c], puzzle.locked[r][c])

        for c in range(N):
            col = [grid[r][c] for r in range(N)]
            self.assertEqual(set(col), expected_set)
            if puzzle.top[c]:
                self.assertEqual(_visible(col), puzzle.top[c])
            if puzzle.bottom[c]:
                self.assertEqual(_visible(reversed(col)), puzzle.bottom[c])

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
                    puzzle = SkyscrapersPuzzle.from_task(item["task"], item["width"], item["height"])
                    self._assert_valid(puzzle, solve(puzzle, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
