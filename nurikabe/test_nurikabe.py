import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from nurikabe.python_constraint_nurikabe import (
    NurikabePuzzle,
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestNurikabeSolver(unittest.TestCase):
    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        grid = [[sol[get_cell_id(r, c)] for c in range(W)] for r in range(H)]
        # No 2x2 black block
        for r in range(H - 1):
            for c in range(W - 1):
                self.assertLess(grid[r][c] + grid[r][c + 1] + grid[r + 1][c] + grid[r + 1][c + 1], 4)
        # Black cells connected
        blacks = {(r, c) for r in range(H) for c in range(W) if grid[r][c] == 1}
        if blacks:
            start = next(iter(blacks))
            seen = {start}
            stack = [start]
            while stack:
                r, c = stack.pop()
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nb = (r + dr, c + dc)
                    if nb in blacks and nb not in seen:
                        seen.add(nb)
                        stack.append(nb)
            self.assertEqual(seen, blacks)
        # White components match clues 1-to-1
        clue_map = {(r, c): s for r, c, s in puzzle.clues}
        whites = {(r, c) for r in range(H) for c in range(W) if grid[r][c] == 0}
        visited = set()
        for cell in whites:
            if cell in visited:
                continue
            comp = {cell}
            stack = [cell]
            while stack:
                r, c = stack.pop()
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nb = (r + dr, c + dc)
                    if nb in whites and nb not in comp:
                        comp.add(nb)
                        stack.append(nb)
            visited |= comp
            found = [clue_map[p] for p in comp if p in clue_map]
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0], len(comp))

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
                    p = NurikabePuzzle.from_task(item["task"], item["width"], item["height"])
                    self._assert_valid(p, solve(p, SolverVersion.V1))


if __name__ == "__main__":
    unittest.main()
