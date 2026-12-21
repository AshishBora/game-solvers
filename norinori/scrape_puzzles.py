"""Scrape Norinori puzzles across size/difficulty buckets from puzzle-norinori.com."""

import argparse
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.puzzle_loop import fetch_task_page, scrape_buckets
from norinori.python_constraint_norinori import NorinoriPuzzle, SolverVersion, solve

BUCKETS = [
    (0, "6x6_normal"),
    (1, "6x6_hard"),
    (2, "8x8_normal"),
    (3, "8x8_hard"),
    (4, "10x10_normal"),
    (5, "10x10_hard"),
    (6, "15x15_normal"),
    (7, "15x15_hard"),
    (8, "20x20_normal"),
    (9, "20x20_hard"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def fetch_puzzle(size_id):
    """Fetch one Norinori puzzle for `size_id` and return `(task, width, height)`."""
    url = f"https://www.puzzle-norinori.com/?size={size_id}"
    html, task = fetch_task_page(url)
    w_match = re.search(r"puzzleWidth:\s*(\d+)", html)
    h_match = re.search(r"puzzleHeight:\s*(\d+)", html)
    if not (w_match and h_match):
        raise RuntimeError(f"Could not parse puzzle dimensions from {url}")
    return task, int(w_match.group(1)), int(h_match.group(1))


def _fetch_verified_item(size_id, label):
    task, width, height = fetch_puzzle(size_id)
    puzzle = NorinoriPuzzle.from_task(task, width=width, height=height)
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"size_id": size_id, "width": width, "height": height, "task": task}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Norinori puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(
        BUCKETS,
        _fetch_verified_item,
        out_path=args.out,
        target_per_bucket=args.per_bucket,
    )
