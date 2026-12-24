import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from tents.python_constraint_tents import (
    PuzzleVersion,
    SolverVersion,
    TentsPuzzle,
    solve,
    get_puzzle,
)


class TestTentsSolver(unittest.TestCase):
    """Tests for Tents CP-SAT solver."""

    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        tents = {(r, c) for r in range(H) for c in range(W) if sol[get_cell_id(r, c)] == 1}
        self.assertEqual(len(tents), len(puzzle.trees))
        self.assertFalse(tents & puzzle.trees)

        for r, target in enumerate(puzzle.row_clues):
            self.assertEqual(sum((r, c) in tents for c in range(W)), target)
        for c, target in enumerate(puzzle.col_clues):
            self.assertEqual(sum((r, c) in tents for r in range(H)), target)
        for r, c in tents:
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr or dc:
                        self.assertNotIn((r + dr, c + dc), tents)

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
                    puzzle = TentsPuzzle.from_task(item["task"], item["width"], item["height"])
                    self._assert_valid(puzzle, solve(puzzle, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
