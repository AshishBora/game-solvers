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

DEFAULT_OUT = Path(__file__).resolve().parent / "recordings" / "color_nonogram_34745_45x45.mp4"


def record_solve(puzzle_id=34745, out_path=DEFAULT_OUT, click_delay_ms=0, viewport=(1600, 1440)):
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

        # Zoom the page so the entire #nonogram_table + palette fit comfortably inside the viewport
        zoom = page.evaluate(
            """([vw, vh]) => {
                const tbl = document.querySelector('#nonogram_table').getBoundingClientRect();
                const pal = document.querySelector('.nonogram_color_table')?.getBoundingClientRect();
                const needW = tbl.width + 60;
                const needH = tbl.height + (pal ? pal.height : 0) + 100;
                const z = Math.min(1.0, (vw - 40) / needW, (vh - 40) / needH);
                document.body.style.zoom = String(z);
                return z;
            }""",
            [vw, vh],
        )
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

        def _measure():
            geom = page.evaluate(
                """() => {
                    const pal = Array.from(document.querySelectorAll('.nonogram_color_table td')).map(td => {
                        const r = td.getBoundingClientRect();
                        return {
                            bg: getComputedStyle(td).backgroundColor,
                            cx: r.left + r.width / 2,
                            cy: r.top + r.height / 2,
                        };
                    });
                    const rows = Array.from(document.querySelectorAll('#nonogram_table .nmtc tr'));
                    const cells = rows.map(tr =>
                        Array.from(tr.querySelectorAll('td')).map(td => {
                            const r = td.getBoundingClientRect();
                            return [r.left + r.width / 2, r.top + r.height / 2, getComputedStyle(td).backgroundColor];
                        })
                    );
                    return {pal, cells};
                }"""
            )
            return {pb["bg"]: (pb["cx"], pb["cy"]) for pb in geom["pal"]}, geom["cells"]

        total_target = sum(
            1
            for r in range(puzzle.height)
            for c in range(puzzle.width)
            if sol[get_cell_id(r, c)] > 0
        )

        for pass_idx in range(6):
            bg_to_pos, cell_info = _measure()
            missing_by_color = {cid: [] for cid in range(1, puzzle.num_colors + 1)}
            for r in range(puzzle.height):
                for c in range(puzzle.width):
                    cid = sol[get_cell_id(r, c)]
                    if cid > 0:
                        want_rgb = puzzle.palette[str(cid)]
                        if cell_info[r][c][2] != want_rgb:
                            missing_by_color[cid].append((r, c))
            total_missing = sum(len(v) for v in missing_by_color.values())
            print(f"Pass {pass_idx + 1}: {total_missing} cells to fill")
            if total_missing == 0:
                break

            for cid, coords in missing_by_color.items():
                if not coords:
                    continue
                # Re-measure before each color in case late-loading ads shifted the table
                bg_to_pos, cell_info = _measure()
                rgb = puzzle.palette[str(cid)]
                if rgb not in bg_to_pos:
                    raise RuntimeError(f"Color {rgb} not found in palette")
                px, py = bg_to_pos[rgb]
                page.mouse.click(px, py)
                page.wait_for_timeout(40)
                for r, c in coords:
                    if cell_info[r][c][2] == rgb:
                        continue
                    cx, cy, _ = cell_info[r][c]
                    page.mouse.click(cx, cy)
                    if click_delay_ms > 0:
                        page.wait_for_timeout(click_delay_ms)
            page.wait_for_timeout(200)

        page.wait_for_timeout(800)
        # Verify exact match for every solved cell and check completion modal
        _, final_cells = _measure()
        matched = sum(
            1
            for r in range(puzzle.height)
            for c in range(puzzle.width)
            if sol[get_cell_id(r, c)] > 0
            and final_cells[r][c][2] == puzzle.palette[str(sol[get_cell_id(r, c)])]
        )
        modal_text = page.evaluate(
            """() => {
                const m = document.querySelector('.ui-dialog, .nonogram_solved, #dialog_solved, .dialog, #nonogram_solved_dialog');
                return m ? m.innerText.trim().slice(0, 120) : null;
            }"""
        )
        print(
            f"Solved #{puzzle_id} ({puzzle.width}x{puzzle.height}, {puzzle.num_colors} colors, zoom={zoom:.2f}) "
            f"in {solve_ms:.2f} ms ({matched}/{total_target} exact cells, modal={modal_text!r})"
        )
        if matched != total_target:
            raise RuntimeError(f"Only {matched}/{total_target} cells matched exact solved color!")
        page.wait_for_timeout(2500)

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
    parser.add_argument("--id", type=int, default=34745, help="nonograms.org/nonograms2 puzzle ID")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--delay-ms", type=int, default=0)
    args = parser.parse_args()
    record_solve(puzzle_id=args.id, out_path=args.out, click_delay_ms=args.delay_ms)
