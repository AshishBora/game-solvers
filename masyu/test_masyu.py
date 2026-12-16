from collections import deque
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from masyu.python_constraint_masyu import (
    MasyuPuzzle,
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestMasyuSolver(unittest.TestCase):
    """Tests for Masyu CP-SAT solver."""

    def _assert_valid_masyu(self, puzzle, sol):
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        h_edges, v_edges = sol["h"], sol["v"]

        adj = {(r, c): [] for r in range(H) for c in range(W)}
        for r, c in h_edges:
            adj[(r, c)].append((r, c + 1))
            adj[(r, c + 1)].append((r, c))
        for r, c in v_edges:
            adj[(r, c)].append((r + 1, c))
            adj[(r + 1, c)].append((r, c))

        active = [cell for cell, nbrs in adj.items() if nbrs]
        self.assertTrue(len(active) > 0)

        for r in range(H):
            for c in range(W):
                deg = len(adj[(r, c)])
                self.assertIn(deg, (0, 2), f"Invalid degree {deg} at {(r, c)}")
                cell = puzzle.grid[r][c]
                if cell != 0:
                    self.assertEqual(deg, 2, f"Circle at {(r, c)} not on loop")

                if cell == 1:  # White: straight through, turn at >= 1 neighbor
                    (r1, c1), (r2, c2) = adj[(r, c)]
                    self.assertTrue(r1 == r2 or c1 == c2, f"White {(r, c)} must go straight")
                    if r1 == r2:  # horizontal
                        turns = [
                            (nr, nc)
                            for nr, nc in ((r1, c1), (r2, c2))
                            if any(rr != nr for rr, _ in adj[(nr, nc)])
                        ]
                    else:  # vertical
                        turns = [
                            (nr, nc)
                            for nr, nc in ((r1, c1), (r2, c2))
                            if any(cc != nc for _, cc in adj[(nr, nc)])
                        ]
                    self.assertGreaterEqual(len(turns), 1, f"White {(r, c)} must turn at neighbor")

                elif cell == 2:  # Black: turn here, straight through both neighbors
                    (r1, c1), (r2, c2) = adj[(r, c)]
                    self.assertTrue(r1 != r2 and c1 != c2, f"Black {(r, c)} must turn")
                    for nr, nc in ((r1, c1), (r2, c2)):
                        (a1, b1), (a2, b2) = adj[(nr, nc)]
                        self.assertTrue(a1 == a2 or b1 == b2, f"Neighbor {(nr, nc)} of black {(r, c)} must go straight")

        # Single connected loop check via BFS
        visited = {active[0]}
        q = deque([active[0]])
        while q:
            cur = q.popleft()
            for nxt in adj[cur]:
                if nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)
        self.assertEqual(len(visited), len(active), "Loop is disconnected (multiple cycles)")

    def test_6x6(self):
        puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
        sol = solve(puzzle, SolverVersion.V1)
        self._assert_valid_masyu(puzzle, sol)

    def test_8x8(self):
        puzzle = get_puzzle(PuzzleVersion.EIGHT_BY_EIGHT)
        sol = solve(puzzle, SolverVersion.V1)
        self._assert_valid_masyu(puzzle, sol)


if __name__ == "__main__":
    unittest.main()