"""Scrape Masyu puzzles across size/difficulty buckets from puzzle-masyu.com."""

import argparse
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.puzzle_loop import fetch_task_page, scrape_buckets
from masyu.python_constraint_masyu import MasyuPuzzle, SolverVersion, solve

BUCKETS = [
    (1, "8x8_easy"),
    (2, "8x8_normal"),
    (3, "8x8_hard"),
    (4, "10x10_easy"),
    (5, "10x10_normal"),
    (6, "10x10_hard"),
    (7, "15x15_easy"),
    (8, "15x15_normal"),
    (9, "15x15_hard"),
    (10, "20x20_easy"),
    (11, "20x20_normal"),
    (12, "20x20_hard"),
    (16, "25x25_easy"),
    (17, "25x25_normal"),
    (18, "25x25_hard"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def fetch_puzzle(size_id):
    """Fetch one Masyu puzzle for `size_id` and return `(task, width, height)`."""
    url = f"https://www.puzzle-masyu.com/?size={size_id}"
    html, task = fetch_task_page(url)
    w_match = re.search(r"puzzleWidth:\s*(\d+)", html)
    h_match = re.search(r"puzzleHeight:\s*(\d+)", html)
    if not (w_match and h_match):
        raise RuntimeError(f"Could not parse puzzle dimensions from {url}")
    return task, int(w_match.group(1)), int(h_match.group(1))


def _fetch_verified_item(size_id, label):
    task, width, height = fetch_puzzle(size_id)
    puzzle = MasyuPuzzle.from_task(task, width=width, height=height)
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"size_id": size_id, "width": width, "height": height, "task": task}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Masyu puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(
        BUCKETS,
        _fetch_verified_item,
        out_path=args.out,
        target_per_bucket=args.per_bucket,
    )