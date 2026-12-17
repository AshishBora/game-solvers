from collections import deque
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from shingoki.python_constraint_shingoki import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)


class TestShingokiSolver(unittest.TestCase):
    """Tests for Shingoki CP-SAT solver."""

    def test_5x5(self):
        puzzle = get_puzzle(PuzzleVersion.FIVE_BY_FIVE)
        sol = solve(puzzle, SolverVersion.V1)
        self.assertIsNotNone(sol)
        VH, VW = puzzle.vh, puzzle.vw
        h_edges, v_edges = sol["h"], sol["v"]

        adj = {(r, c): [] for r in range(VH) for c in range(VW)}
        for r, c in h_edges:
            adj[(r, c)].append((r, c + 1))
            adj[(r, c + 1)].append((r, c))
        for r, c in v_edges:
            adj[(r, c)].append((r + 1, c))
            adj[(r + 1, c)].append((r, c))

        active = [pt for pt, nbrs in adj.items() if nbrs]
        for pt in active:
            self.assertEqual(len(adj[pt]), 2)

        def ray_len(r, c, dr, dc):
            cnt = 0
            while True:
                nr, nc = r + dr, c + dc
                if dr == 0 and (r, min(c, nc)) in h_edges:
                    cnt += 1
                elif dc == 0 and (min(r, nr), c) in v_edges:
                    cnt += 1
                else:
                    break
                r, c = nr, nc
            return cnt

        for r in range(VH):
            for c in range(VW):
                clue = puzzle.vertices[r][c]
                if clue == 0:
                    continue
                self.assertEqual(len(adj[(r, c)]), 2)
                (r1, c1), (r2, c2) = adj[(r, c)]
                if clue > 0:
                    self.assertTrue(r1 == r2 or c1 == c2)
                else:
                    self.assertTrue(r1 != r2 and c1 != c2)
                total = sum(ray_len(r, c, dr, dc) for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)))
                self.assertEqual(total, abs(clue))

        visited = {active[0]}
        q = deque([active[0]])
        while q:
            cur = q.popleft()
            for nxt in adj[cur]:
                if nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)
        self.assertEqual(len(visited), len(active))


if __name__ == "__main__":
    unittest.main()
