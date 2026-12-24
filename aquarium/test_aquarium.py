import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from aquarium.python_constraint_aquarium import (
    AquariumPuzzle,
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)
from common.grid import get_cell_id


class TestAquariumSolver(unittest.TestCase):
    """Tests for Aquarium CP-SAT solver."""

    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        for r, target in enumerate(puzzle.row_clues):
            self.assertEqual(sum(sol[get_cell_id(r, c)] for c in range(W)), target)
        for c, target in enumerate(puzzle.col_clues):
            self.assertEqual(sum(sol[get_cell_id(r, c)] for r in range(H)), target)
        by_reg_row = {}
        for r in range(H):
            for c in range(W):
                aid = puzzle.areas[r][c]
                v = sol[get_cell_id(r, c)]
                by_reg_row.setdefault(aid, {}).setdefault(r, set()).add(v)
        for aid, rmap in by_reg_row.items():
            for r, vals in rmap.items():
                self.assertEqual(len(vals), 1)
            rows = sorted(rmap)
            for r1, r2 in zip(rows, rows[1:]):
                self.assertLessEqual(next(iter(rmap[r1])), next(iter(rmap[r2])))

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
                    puzzle = AquariumPuzzle.from_task(item["task"], item["width"], item["height"])
                    self._assert_valid(puzzle, solve(puzzle, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
