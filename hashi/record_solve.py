"""Record a video of Playwright solving a live puzzle-bridges.com (Hashi) board."""

import argparse
from pathlib import Path
import sys
import time

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.record import record_puzzle_solve
from hashi.python_constraint_hashi import HashiPuzzle, SolverVersion, solve

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "hashi_40x50_monthly.mp4"


def record_solve(size_id=14, out_path=DEFAULT_OUT, click_delay_ms=0):
    url = f"https://www.puzzle-bridges.com/?size={size_id}"

    def _play(page):
        meta = page.evaluate(
            "() => ({ task: typeof task !== 'undefined' ? task : null, width: Game?.puzzleWidth || 40, height: Game?.puzzleHeight || 50 })"
        )
        puzzle = HashiPuzzle.from_task(meta["task"], width=meta["width"], height=meta["height"])
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError("No solution found")
        print(f"Solved {puzzle.width}x{puzzle.height} in {solve_ms:.2f} ms ({len(sol)} segments, {sum(sol.values())} bridges)")
        frame_loc = page.locator(".pz-s-board-frame")

        def _drag_seg(p1, p2, times, rect, cw, ch, px, py, use_click=False):
            (r1, c1), (r2, c2) = p1, p2
            if use_click:
                mx = rect["x"] + px + ((c1 + c2) / 2.0 + 0.5) * cw
                my = rect["y"] + py + ((r1 + r2) / 2.0 + 0.5) * ch
                for _ in range(times):
                    page.mouse.click(mx, my)
                    if click_delay_ms > 0:
                        page.wait_for_timeout(click_delay_ms)
                return
            x1 = rect["x"] + px + (c1 + 0.5) * cw
            y1 = rect["y"] + py + (r1 + 0.5) * ch
            x2 = rect["x"] + px + (c2 + 0.5) * cw
            y2 = rect["y"] + py + (r2 + 0.5) * ch
            for _ in range(times):
                page.mouse.move(x1, y1)
                page.mouse.down()
                page.mouse.move(x2, y2, steps=4)
                page.mouse.up()
                if click_delay_ms > 0:
                    page.wait_for_timeout(click_delay_ms)

        items = sorted(sol.items())
        for r_idx in range(4):
            cs = page.evaluate("() => Game.currentState.cellStatus")
            cur = {}
            for st in cs:
                r, c = st["row"], st["col"]
                if st.get("right") and st["right"]["col"] > c:
                    cur[((r, c), (r, st["right"]["col"]))] = st["right"]["bridges"]
                if st.get("bottom") and st["bottom"]["row"] > r:
                    cur[((r, c), (st["bottom"]["row"], c))] = st["bottom"]["bridges"]
            todo = []
            for seg, want in items:
                have = cur.get(seg, 0)
                if have != want:
                    todo.append((seg, (want - have) % 3))
            print(f"Pass {r_idx + 1}: {len(todo)} segments todo")
            if not todo:
                break
            for i, ((p1, p2), drags) in enumerate(todo):
                if i % 40 == 0:
                    rect = frame_loc.bounding_box()
                    if puzzle.height != puzzle.width:
                        cell_px = (rect["height"] - rect["width"]) / (puzzle.height - puzzle.width)
                        cw = ch = cell_px
                        px = (rect["width"] - puzzle.width * cw) / 2.0
                        py = (rect["height"] - puzzle.height * ch) / 2.0
                    else:
                        px = py = 6.0
                        cw = (rect["width"] - 2 * px) / puzzle.width
                        ch = (rect["height"] - 2 * py) / puzzle.height
                _drag_seg(p1, p2, drags, rect, cw, ch, px, py, use_click=(r_idx >= 2))

    record_puzzle_solve(url, ".pz-s-board-frame", _play, out_path, viewport=(1280, 1280))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Hashi board.")
    parser.add_argument("--size", type=int, default=14, help="14=40x50 Special Monthly")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=0)
    args = parser.parse_args()
    record_solve(size_id=args.size, out_path=args.out, click_delay_ms=args.delay_ms)
