"""Scrape Mosaic puzzles across size/difficulty buckets from puzzle-minesweeper.com."""

import argparse
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.puzzle_loop import fetch_task_page, scrape_buckets
from mosaic.python_constraint_mosaic import MosaicPuzzle, SolverVersion, solve

BUCKETS = [
    ("mosaic-5x5-easy", "5x5_easy"),
    ("mosaic-5x5-hard", "5x5_hard"),
    ("mosaic-7x7-easy", "7x7_easy"),
    ("mosaic-7x7-hard", "7x7_hard"),
    ("mosaic-10x10-easy", "10x10_easy"),
    ("mosaic-10x10-hard", "10x10_hard"),
    ("mosaic-15x15-easy", "15x15_easy"),
    ("mosaic-15x15-hard", "15x15_hard"),
    ("mosaic-20x20-easy", "20x20_easy"),
    ("mosaic-20x20-hard", "20x20_hard"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def fetch_puzzle(slug):
    """Fetch one Mosaic puzzle for `slug` and return `(task, width, height)`."""
    url = f"https://www.puzzle-minesweeper.com/{slug}/"
    html, task = fetch_task_page(url)
    w_match = re.search(r"puzzleWidth:\s*(\d+)", html)
    h_match = re.search(r"puzzleHeight:\s*(\d+)", html)
    if not (w_match and h_match):
        raise RuntimeError(f"Could not parse puzzle dimensions from {url}")
    return task, int(w_match.group(1)), int(h_match.group(1))


def _fetch_verified_item(slug, label):
    task, width, height = fetch_puzzle(slug)
    puzzle = MosaicPuzzle.from_task(task, width=width, height=height)
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"slug": slug, "width": width, "height": height, "task": task}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Mosaic puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(
        BUCKETS,
        _fetch_verified_item,
        out_path=args.out,
        target_per_bucket=args.per_bucket,
    )
