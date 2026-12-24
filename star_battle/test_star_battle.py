import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from star_battle.python_constraint_star_battle import (
    PuzzleVersion,
    SolverVersion,
    StarBattlePuzzle,
    get_puzzle,
    solve,
)


class TestStarBattleSolver(unittest.TestCase):
    """Tests for Star Battle CP-SAT solver."""

    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        H, W, K = puzzle.height, puzzle.width, puzzle.stars
        stars = {(r, c) for r in range(H) for c in range(W) if sol[get_cell_id(r, c)] == 1}

        for r in range(H):
            self.assertEqual(sum((r, c) in stars for c in range(W)), K)
        for c in range(W):
            self.assertEqual(sum((r, c) in stars for r in range(H)), K)

        regions = {}
        for r in range(H):
            for c in range(W):
                regions.setdefault(puzzle.areas[r][c], []).append((r, c))
        for cells in regions.values():
            self.assertEqual(sum((r, c) in stars for r, c in cells), K)

        for r, c in stars:
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr or dc:
                        self.assertNotIn((r + dr, c + dc), stars)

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
                    puzzle = StarBattlePuzzle.from_task(
                        item["task"], item["width"], item["height"], stars=item.get("stars", 1)
                    )
                    self._assert_valid(puzzle, solve(puzzle, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
