"""Shared Playwright + FFmpeg screen-recording harness for puzzle-loop games."""

from pathlib import Path
import shutil
import subprocess

from playwright.sync_api import sync_playwright


def dismiss_consent(page):
    """Best-effort dismissal of cookie/consent banners."""
    for selector in (
        ".fc-cta-consent",
        "button:has-text('Agree')",
        "button:has-text('Accept')",
        "button:has-text('Accept all')",
    ):
        loc = page.locator(selector).first
        try:
            if loc.is_visible(timeout=1500):
                loc.click()
                return
        except Exception:
            pass


def fill_pz_grid(page, n, moves, delay_ms=15):
    """Click `(r, c)` cells on an `n x n` `.pz-s-board-frame` SVG board and optionally press a key.

    `moves` is an iterable of `(r, c)` or `(r, c, key)` tuples.
    """
    frame_rect = page.locator(".pz-s-board-frame").bounding_box()
    cell_w = frame_rect["width"] / n
    cell_h = frame_rect["height"] / n
    for move in moves:
        r, c = move[0], move[1]
        cx = frame_rect["x"] + (c + 0.5) * cell_w
        cy = frame_rect["y"] + (r + 0.5) * cell_h
        page.mouse.click(cx, cy)
        if len(move) > 2 and move[2] is not None:
            page.keyboard.press(str(move[2]))
        if delay_ms > 0:
            page.wait_for_timeout(delay_ms)


def set_cell_states(page, width, height, wants, delay_ms=5, rounds=4):
    """Click cells of a `width x height` `.pz-s-board-frame` board until `cellStatus` matches `wants`.

    `wants` maps `(r, c)` to the desired `Game.currentState.cellStatus[r][c]` value. Each cell is
    clicked once per round and re-checked, so it works regardless of the site's click cycle order.
    """
    frame_loc = page.locator(".pz-s-board-frame")
    pending = dict(wants)
    for _ in range(rounds):
        if not pending:
            break
        for i, (r, c) in enumerate(pending):
            if i % 20 == 0:
                # Re-measure often: late-loading ads can shift the board and misdirect clicks.
                frame_rect = frame_loc.bounding_box()
                cell_w = frame_rect["width"] / width
                cell_h = frame_rect["height"] / height
            page.mouse.click(
                frame_rect["x"] + (c + 0.5) * cell_w,
                frame_rect["y"] + (r + 0.5) * cell_h,
            )
            if delay_ms > 0:
                page.wait_for_timeout(delay_ms)
        status = _read_cell_status(page)
        pending = {rc: v for rc, v in pending.items() if status[rc[0]][rc[1]] != v}
    return pending


def _read_cell_status(page, attempts=4):
    """Read `Game.currentState.cellStatus`, tolerating an ad-triggered page reload."""
    for attempt in range(attempts):
        try:
            return page.evaluate("() => Game.currentState.cellStatus")
        except Exception:
            if attempt == attempts - 1:
                raise
            page.wait_for_load_state("domcontentloaded")
            page.locator(".pz-s-board-frame").first.wait_for(state="visible", timeout=15000)
            page.wait_for_timeout(500)


def record_puzzle_solve(url, ready_selector, play_fn, out_path, viewport=(1280, 960)):
    """Open `url` in Playwright, run `play_fn(page)`, submit `#btnReady`, and save video."""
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
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.locator(ready_selector).first.wait_for(state="visible", timeout=15000)
        dismiss_consent(page)

        page.evaluate(
            "() => document.querySelector('#game')?.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' })"
        )
        page.wait_for_timeout(400)

        play_fn(page)

        try:
            page.locator("#btnReady").click(no_wait_after=True, timeout=3000)
        except Exception:
            pass
        banner = page.locator(":text('Congratulations!')").first
        banner.wait_for(state="visible", timeout=15000)
        print("Banner:", banner.inner_text().strip())
        page.evaluate(
            "() => document.querySelector('#game')?.scrollIntoView({ block: 'end', inline: 'center', behavior: 'instant' })"
        )
        page.wait_for_timeout(1500)

        video_path = Path(page.video.path())
        context.close()
        browser.close()

    if out_path.suffix.lower() == ".mp4":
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
    else:
        shutil.move(str(video_path), str(out_path))

    shutil.rmtree(tmp_video_dir, ignore_errors=True)
    print(f"Saved recording to {out_path}")
