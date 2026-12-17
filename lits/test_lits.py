from collections import deque
from pathlib import Path
import sys
import unittest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from lits.python_constraint_lits import (
    PuzzleVersion,
    SHAPE_ORIENTATIONS,
    SolverVersion,
    _normalize,
    get_puzzle,
    solve,
)


class TestLITSSolver(unittest.TestCase):
    """Tests for LITS CP-SAT solver."""

    def test_6x6(self):
        puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
        sol = solve(puzzle, SolverVersion.V1)
        self.assertIsNotNone(sol)
        H, W = puzzle.height, puzzle.width
        shaded = {(r, c) for r in range(H) for c in range(W) if sol[get_cell_id(r, c)] == 1}

        regions = {}
        for r in range(H):
            for c in range(W):
                if (r, c) in shaded:
                    regions.setdefault(puzzle.areas[r][c], []).append((r, c))

        reg_shapes = {}
        for reg_id, cells in regions.items():
            self.assertEqual(len(cells), 4)
            norm = _normalize(cells)
            shape = next(
                (sh for sh, orients in SHAPE_ORIENTATIONS.items() if norm in orients),
                None,
            )
            self.assertIsNotNone(shape)
            reg_shapes[reg_id] = shape

        for r in range(H):
            for c in range(W):
                if (r, c) not in shaded:
                    continue
                for dr, dc in ((1, 0), (0, 1)):
                    nr, nc = r + dr, c + dc
                    if (nr, nc) in shaded and puzzle.areas[r][c] != puzzle.areas[nr][nc]:
                        self.assertNotEqual(
                            reg_shapes[puzzle.areas[r][c]],
                            reg_shapes[puzzle.areas[nr][nc]],
                        )

        for r in range(H - 1):
            for c in range(W - 1):
                cnt = sum(
                    (r + dr, c + dc) in shaded
                    for dr in (0, 1)
                    for dc in (0, 1)
                )
                self.assertLessEqual(cnt, 3)

        start = next(iter(shaded))
        visited = {start}
        q = deque([start])
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nxt = (r + dr, c + dc)
                if nxt in shaded and nxt not in visited:
                    visited.add(nxt)
                    q.append(nxt)
        self.assertEqual(len(visited), len(shaded))


if __name__ == "__main__":
    unittest.main()
