from collections import deque
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from battleships.python_constraint_battleships import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)
from common.grid import get_cell_id


class TestBattleshipsSolver(unittest.TestCase):
    """Tests for Battleships CP-SAT solver."""

    def test_6x6(self):
        puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
        sol = solve(puzzle, SolverVersion.V1)
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        ship = {(r, c) for r in range(H) for c in range(W) if sol[get_cell_id(r, c)] == 1}

        for r, target in enumerate(puzzle.row_clues):
            self.assertEqual(sum((r, c) in ship for c in range(W)), target)
        for c, target in enumerate(puzzle.col_clues):
            self.assertEqual(sum((r, c) in ship for r in range(H)), target)

        for r in range(H - 1):
            for c in range(W - 1):
                self.assertFalse((r, c) in ship and (r + 1, c + 1) in ship)
                self.assertFalse((r, c + 1) in ship and (r + 1, c) in ship)

        seen = set()
        counts = {}
        for cell in ship:
            if cell in seen:
                continue
            comp = []
            q = deque([cell])
            seen.add(cell)
            while q:
                r, c = q.popleft()
                comp.append((r, c))
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nxt = (r + dr, c + dc)
                    if nxt in ship and nxt not in seen:
                        seen.add(nxt)
                        q.append(nxt)
            counts[len(comp)] = counts.get(len(comp), 0) + 1
        for idx, cnt in enumerate(puzzle.fleet):
            self.assertEqual(counts.get(idx + 1, 0), cnt)


if __name__ == "__main__":
    unittest.main()
