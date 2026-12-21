"""Scrape a representative set of Color Nonograms from nonograms.org/nonograms2."""

import argparse
import json
from pathlib import Path
import re
import urllib.request

from playwright.sync_api import sync_playwright

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"

BUCKETS = [
    ("5x5_to_10x10", 5, 10, 5, 10),
    ("11x11_to_15x15", 11, 15, 11, 15),
    ("16x16_to_20x20", 16, 20, 16, 20),
    ("21x21_to_30x30", 21, 30, 21, 30),
    ("31x31_to_45x45", 31, 45, 31, 45),
]


def search_puzzle_urls(w_min, w_max, h_min, h_max, limit=3):
    """Query nonograms.org/search for top-rated Color Nonograms in the size range."""
    url = (
        f"https://www.nonograms.org/search?colors=2"
        f"&width_min={w_min}&width_max={w_max}"
        f"&height_min={h_min}&height_max={h_max}&sort=4"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
    links = list(dict.fromkeys(re.findall(r"https://www\.nonograms\.org/nonograms2/i/\d+", html)))
    return links[:limit]


def extract_puzzle_from_page(page, url):
    """Open `url` in Playwright and extract `(title, width, height, palette, row_clues, col_clues)`."""
    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    page.locator("#nonogram_table .nmtl tr").first.wait_for(state="visible", timeout=15000)
    raw = page.evaluate(
        """() => {
            const titleEl = document.querySelector('h1');
            const topRows = Array.from(document.querySelectorAll('#nonogram_table .nmtt tr'));
            const top = topRows.map(tr =>
                Array.from(tr.cells).map(td => ({
                    txt: td.innerText.trim(),
                    bg: getComputedStyle(td).backgroundColor,
                }))
            );
            const leftRows = Array.from(document.querySelectorAll('#nonogram_table .nmtl tr'));
            const left = leftRows.map(tr =>
                Array.from(tr.cells).map(td => ({
                    txt: td.innerText.trim(),
                    bg: getComputedStyle(td).backgroundColor,
                }))
            );
            return {
                title: titleEl ? titleEl.innerText.trim() : document.title,
                top,
                left,
            };
        }"""
    )

    height = len(raw["left"])
    width = len(raw["top"][0]) if raw["top"] else 0

    color_to_id = {}

    def _cid(bg):
        if bg not in color_to_id:
            color_to_id[bg] = len(color_to_id) + 1
        return color_to_id[bg]

    row_clues = []
    for row in raw["left"]:
        clues = []
        for cell in row:
            if cell["txt"].isdigit():
                clues.append([int(cell["txt"]), _cid(cell["bg"])])
        row_clues.append(clues)

    col_clues = []
    for c in range(width):
        clues = []
        for r in range(len(raw["top"])):
            cell = raw["top"][r][c]
            if cell["txt"].isdigit():
                clues.append([int(cell["txt"]), _cid(cell["bg"])])
        col_clues.append(clues)

    palette = {str(cid): rgb for rgb, cid in color_to_id.items()}
    return {
        "id": url.rsplit("/", 1)[-1],
        "url": url,
        "title": raw["title"],
        "width": width,
        "height": height,
        "num_colors": len(palette),
        "palette": palette,
        "row_clues": row_clues,
        "col_clues": col_clues,
    }


def scrape_representative(per_bucket=3, out_path=DEFAULT_DATA_PATH):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    result = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="chrome")
        page = browser.new_page()
        for label, w_min, w_max, h_min, h_max in BUCKETS:
            urls = search_puzzle_urls(w_min, w_max, h_min, h_max, limit=per_bucket)
            items = []
            for url in urls:
                item = extract_puzzle_from_page(page, url)
                items.append(item)
                print(
                    f"[{label}] {item['id']} ({item['width']}x{item['height']}, "
                    f"{item['num_colors']} colors): {item['title']}"
                )
            result[label] = items
        browser.close()

    out_path.write_text(json.dumps(result, indent=2))
    total = sum(len(v) for v in result.values())
    print(f"Saved {total} puzzles across {len(result)} buckets to {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape representative Color Nonograms.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_representative(per_bucket=args.per_bucket, out_path=args.out)
