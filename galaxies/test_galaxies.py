import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from galaxies.python_constraint_galaxies import (
    GalaxiesPuzzle,
    PuzzleVersion,
    SolverVersion,
    decode_stars,
    get_puzzle,
    solve,
)


class TestGalaxiesSolver(unittest.TestCase):
    """Tests for Galaxies CP-SAT solver."""

    def test_decode_stars(self):
        self.assertEqual(
            decode_stars("bomzgef", 5, 5),
            [(1, 0), (7, 1), (2, 3), (7, 6), (3, 7), (0, 8)],
        )

    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        region = {(r, c): sol[get_cell_id(r, c)] for r in range(H) for c in range(W)}

        for k, (sx, sy) in enumerate(puzzle.stars):
            cells = {rc for rc, v in region.items() if v == k}
            self.assertTrue(cells)
            # Rotational symmetry about the center
            for r, c in cells:
                self.assertIn((sy - r, sx - c), cells)
            # Center cells belong to the galaxy
            for r in {sy // 2, (sy + 1) // 2}:
                for c in {sx // 2, (sx + 1) // 2}:
                    self.assertIn((r, c), cells)
            # Connectivity
            start = next(iter(cells))
            seen = {start}
            stack = [start]
            while stack:
                r, c = stack.pop()
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nxt = (r + dr, c + dc)
                    if nxt in cells and nxt not in seen:
                        seen.add(nxt)
                        stack.append(nxt)
            self.assertEqual(seen, cells)

        # Every galaxy contains exactly one center
        self.assertEqual(len(set(region.values())), len(puzzle.stars))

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
                    puzzle = GalaxiesPuzzle.from_task(item["task"], item["width"], item["height"])
                    self._assert_valid(puzzle, solve(puzzle, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
