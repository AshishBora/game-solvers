from collections import defaultdict
import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from jigsaw_sudoku.python_constraint_jigsaw_sudoku import (
    JigsawSudokuPuzzle,
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestJigsawSudokuSolver(unittest.TestCase):
    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        n = puzzle.n
        grid = [[sol[get_cell_id(r, c)] for c in range(n)] for r in range(n)]
        expected = set(range(1, n + 1))
        by_region = defaultdict(set)
        for r in range(n):
            self.assertEqual(set(grid[r]), expected)
            for c in range(n):
                if puzzle.givens[r][c]:
                    self.assertEqual(grid[r][c], puzzle.givens[r][c])
                by_region[puzzle.regions[r][c]].add(grid[r][c])
        for c in range(n):
            self.assertEqual({grid[r][c] for r in range(n)}, expected)
        for vals in by_region.values():
            self.assertEqual(vals, expected)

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
                    p = JigsawSudokuPuzzle.from_task(item["task"], item["width"], item["height"])
                    self._assert_valid(p, solve(p, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
