"""Record a video of Playwright solving a live Color Nonogram on nonograms.org/nonograms2."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from color_nonograms.python_constraint_color_nonograms import (
    ColorNonogramPuzzle,
    SolverVersion,
    solve,
)
from color_nonograms.scrape_puzzles import extract_puzzle_from_page
from common.grid import get_cell_id
from common.record import dismiss_consent

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "color_nonogram_63898_25x25.mp4"


def record_solve(puzzle_id=63898, out_path=DEFAULT_OUT, click_delay_ms=5, viewport=(1280, 960)):
    """Open nonograms.org/nonograms2/i/<puzzle_id>, solve it, and save an MP4 video."""
    url = f"https://www.nonograms.org/nonograms2/i/{puzzle_id}"
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_video_dir = out_path.parent / f"_tmp_video_{out_path.stem}"
    if tmp_video_dir.exists():
        shutil.rmtree(tmp_video_dir)
    tmp_video_dir.mkdir(parents=True)

    vw, vh = viewport
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True, channel="chrome")
        except Exception:
            browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": vw, "height": vh},
            record_video_dir=str(tmp_video_dir),
            record_video_size={"width": vw, "height": vh},
        )
        page = context.new_page()
        item = extract_puzzle_from_page(page, url)
        dismiss_consent(page)

        page.evaluate(
            "() => document.querySelector('#nonogram_table')?.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' })"
        )
        page.wait_for_timeout(400)

        puzzle = ColorNonogramPuzzle.from_dict(item)
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V1)
        solve_ms = (time.perf_counter() - t0) * 1000.0
        if sol is None:
            raise RuntimeError(f"No solution found for puzzle {puzzle_id}")

        palette_boxes = page.evaluate(
            """() => Array.from(document.querySelectorAll('.nonogram_color_table td')).map(td => {
                const r = td.getBoundingClientRect();
                return {
                    bg: getComputedStyle(td).backgroundColor,
                    cx: r.left + r.width / 2,
                    cy: r.top + r.height / 2,
                };
            })"""
        )
        bg_to_pos = {pb["bg"]: (pb["cx"], pb["cy"]) for pb in palette_boxes}

        grid_rect = page.locator("#nonogram_table .nmtc").bounding_box()
        cw = grid_rect["width"] / puzzle.width
        ch = grid_rect["height"] / puzzle.height

        total_filled = 0
        for cid in range(1, puzzle.num_colors + 1):
            rgb = puzzle.palette[str(cid)]
            if rgb not in bg_to_pos:
                raise RuntimeError(f"Color {rgb} not found in palette")
            px, py = bg_to_pos[rgb]
            page.mouse.click(px, py)
            if click_delay_ms > 0:
                page.wait_for_timeout(click_delay_ms)

            for r in range(puzzle.height):
                for c in range(puzzle.width):
                    if sol[get_cell_id(r, c)] == cid:
                        cx = grid_rect["x"] + (c + 0.5) * cw
                        cy = grid_rect["y"] + (r + 0.5) * ch
                        page.mouse.click(cx, cy)
                        total_filled += 1
                        if click_delay_ms > 0:
                            page.wait_for_timeout(click_delay_ms)

        print(
            f"Solved #{puzzle_id} ({puzzle.width}x{puzzle.height}, {puzzle.num_colors} colors) "
            f"in {solve_ms:.2f} ms ({total_filled} cells)"
        )
        page.wait_for_timeout(2000)

        video_path = Path(page.video.path())
        context.close()
        browser.close()

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out_path),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    shutil.rmtree(tmp_video_dir, ignore_errors=True)
    print(f"Saved recording to {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record Playwright solving a Color Nonogram.")
    parser.add_argument("--id", type=int, default=63898, help="nonograms.org/nonograms2 puzzle ID")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=5)
    args = parser.parse_args()
    record_solve(puzzle_id=args.id, out_path=args.out, click_delay_ms=args.delay_ms)
