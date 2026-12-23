"""Record a video of Playwright solving a live puzzle-galaxies.com board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from common.record import record_puzzle_solve
from galaxies.python_constraint_galaxies import GalaxiesPuzzle, SolverVersion, solve

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "galaxies_30x30_monthly.mp4"


def wall_edges(sol, width, height):
    """Return `{edge_index: (x_cells, y_cells)}` for every wall between differently-owned cells.

    Edge indexing on the site: horizontal separators first (`r * W + c`, between rows `r`/`r+1`),
    then vertical separators (`(H - 1) * W + r * (W - 1) + c`, between cols `c`/`c+1`).
    Positions are in cell units from the board's top-left corner.
    """
    edges = {}
    for r in range(height - 1):
        for c in range(width):
            if sol[get_cell_id(r, c)] != sol[get_cell_id(r + 1, c)]:
                edges[r * width + c] = (c + 0.5, r + 1.0)
    for r in range(height):
        for c in range(width - 1):
            if sol[get_cell_id(r, c)] != sol[get_cell_id(r, c + 1)]:
                edges[(height - 1) * width + r * (width - 1) + c] = (c + 1.0, r + 0.5)
    return edges


def record_solve(size_id=10, out_path=DEFAULT_OUT, click_delay_ms=5):
    """Open puzzle-galaxies.com/?size=<size_id>, solve it, and save a video."""
    url = f"https://www.puzzle-galaxies.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            """() => ({
                task: typeof task !== 'undefined' ? task : null,
                width: Game?.puzzleWidth || 30,
                height: Game?.puzzleHeight || 30,
            })"""
        )
        puzzle = GalaxiesPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")

        edges = wall_edges(sol, puzzle.width, puzzle.height)
        print(
            f"Solved {puzzle.width}x{puzzle.height} in {solve_ms:.2f} ms "
            f"({len(puzzle.stars)} galaxies, {len(edges)} walls)"
        )

        frame_rect = page.locator(".pz-s-board-frame").bounding_box()
        cw = frame_rect["width"] / puzzle.width
        ch = frame_rect["height"] / puzzle.height
        pending = dict(edges)
        for _ in range(4):
            if not pending:
                break
            for (ex, ey) in pending.values():
                page.mouse.click(frame_rect["x"] + ex * cw, frame_rect["y"] + ey * ch)
                if click_delay_ms > 0:
                    page.wait_for_timeout(click_delay_ms)
            state = page.evaluate("() => Game.currentState.edges")
            pending = {i: p for i, p in pending.items() if state[i] != 1}
        if pending:
            print(f"WARNING: {len(pending)} walls not set")

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Galaxies board.")
    parser.add_argument("--size", type=int, default=10, help="puzzle-galaxies.com size ID (10=30x30 Special Monthly)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=5)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
