import json
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from color_nonograms.python_constraint_color_nonograms import (
    ColorNonogramPuzzle,
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)
from common.grid import get_cell_id


def _extract_runs(line):
    runs = []
    cur_color = 0
    cur_len = 0
    for v in line:
        if v == 0:
            if cur_len:
                runs.append((cur_len, cur_color))
                cur_color = 0
                cur_len = 0
        elif v == cur_color:
            cur_len += 1
        else:
            if cur_len:
                runs.append((cur_len, cur_color))
            cur_color = v
            cur_len = 1
    if cur_len:
        runs.append((cur_len, cur_color))
    return runs


class TestColorNonogramsSolver(unittest.TestCase):
    """Tests for Color Nonogram CP-SAT solver."""

    def _assert_valid(self, puzzle, sol):
        self.assertIsNotNone(sol)
        for r, expected in enumerate(puzzle.row_clues):
            line = [sol[get_cell_id(r, c)] for c in range(puzzle.width)]
            self.assertEqual(_extract_runs(line), expected)
        for c, expected in enumerate(puzzle.col_clues):
            line = [sol[get_cell_id(r, c)] for r in range(puzzle.height)]
            self.assertEqual(_extract_runs(line), expected)

    def test_5x5_color(self):
        puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE_COLOR)
        sol = solve(puzzle, SolverVersion.V1)
        self._assert_valid(puzzle, sol)

    def test_scraped_puzzles(self):
        data_path = Path(__file__).resolve().parent / "data" / "puzzles.json"
        if not data_path.exists():
            self.skipTest("Scraped puzzles.json not present")
        data = json.loads(data_path.read_text())
        for bucket, items in data.items():
            for item in items:
                with self.subTest(bucket=bucket, id=item["id"]):
                    puzzle = ColorNonogramPuzzle.from_dict(item)
                    sol = solve(puzzle, SolverVersion.V1)
                    self._assert_valid(puzzle, sol)


if __name__ == "__main__":
    unittest.main()
