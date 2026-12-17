"""Scrape Binairo+ puzzles across size/difficulty buckets from puzzle-binairo.com."""

import argparse
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from binairo_plus.python_constraint_binairo_plus import (
    BinairoPlusPuzzle,
    SolverVersion,
    solve,
)
from common.puzzle_loop import fetch_task_page, scrape_buckets

BUCKETS = [
    ("binairo-plus-6x6-easy", "6x6_easy"),
    ("binairo-plus-6x6-hard", "6x6_hard"),
    ("binairo-plus-8x8-easy", "8x8_easy"),
    ("binairo-plus-8x8-hard", "8x8_hard"),
    ("binairo-plus-10x10-easy", "10x10_easy"),
    ("binairo-plus-10x10-hard", "10x10_hard"),
    ("binairo-plus-14x14-easy", "14x14_easy"),
    ("binairo-plus-14x14-hard", "14x14_hard"),
    ("binairo-plus-20x20-easy", "20x20_easy"),
    ("binairo-plus-20x20-hard", "20x20_hard"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def fetch_puzzle(slug):
    """Fetch one Binairo+ puzzle for `slug` and return `(task, width, height)`."""
    url = f"https://www.puzzle-binairo.com/{slug}/"
    html, task = fetch_task_page(url)
    w_match = re.search(r"puzzleWidth:\s*(\d+)", html)
    h_match = re.search(r"puzzleHeight:\s*(\d+)", html)
    if not (w_match and h_match):
        raise RuntimeError(f"Could not parse puzzle dimensions from {url}")
    return task, int(w_match.group(1)), int(h_match.group(1))


def _fetch_verified_item(slug, label):
    task, width, height = fetch_puzzle(slug)
    puzzle = BinairoPlusPuzzle.from_task(task, width=width, height=height)
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"slug": slug, "width": width, "height": height, "task": task}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Binairo+ puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(
        BUCKETS,
        _fetch_verified_item,
        out_path=args.out,
        target_per_bucket=args.per_bucket,
    )
