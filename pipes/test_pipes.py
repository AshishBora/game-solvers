from collections import deque
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from pipes.python_constraint_pipes import (
    DOWN,
    LEFT,
    PuzzleVersion,
    RIGHT,
    SolverVersion,
    UP,
    _rotate_shl,
    get_puzzle,
    solve,
)


class TestPipesSolver(unittest.TestCase):
    """Tests for Pipes CP-SAT solver."""

    def test_4x4(self):
        puzzle = get_puzzle(PuzzleVersion.FOUR_BY_FOUR)
        sol = solve(puzzle, SolverVersion.V1)
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        rotated = [
            [_rotate_shl(puzzle.masks[r][c], sol[get_cell_id(r, c)]) for c in range(W)]
            for r in range(H)
        ]

        adj = {(r, c): [] for r in range(H) for c in range(W)}
        edge_count = 0
        for r in range(H):
            for c in range(W):
                m = rotated[r][c]
                if r == 0:
                    self.assertEqual(m & UP, 0)
                if r == H - 1:
                    self.assertEqual(m & DOWN, 0)
                if c == 0:
                    self.assertEqual(m & LEFT, 0)
                if c == W - 1:
                    self.assertEqual(m & RIGHT, 0)
                if c + 1 < W:
                    self.assertEqual(bool(m & RIGHT), bool(rotated[r][c + 1] & LEFT))
                    if m & RIGHT:
                        adj[(r, c)].append((r, c + 1))
                        adj[(r, c + 1)].append((r, c))
                        edge_count += 1
                if r + 1 < H:
                    self.assertEqual(bool(m & DOWN), bool(rotated[r + 1][c] & UP))
                    if m & DOWN:
                        adj[(r, c)].append((r + 1, c))
                        adj[(r + 1, c)].append((r, c))
                        edge_count += 1

        self.assertEqual(edge_count, H * W - 1)
        visited = {(0, 0)}
        q = deque([(0, 0)])
        while q:
            cur = q.popleft()
            for nxt in adj[cur]:
                if nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)
        self.assertEqual(len(visited), H * W)


if __name__ == "__main__":
    unittest.main()
