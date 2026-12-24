"""Scrape Skyscrapers puzzles across size/difficulty buckets from puzzle-skyscrapers.com."""

import argparse
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.puzzle_loop import fetch_task_page, scrape_buckets
from skyscrapers.python_constraint_skyscrapers import (
    SkyscrapersPuzzle,
    SolverVersion,
    solve,
)

BUCKETS = [
    (0, "4x4_easy"),
    (2, "4x4_hard"),
    (3, "5x5_easy"),
    (5, "5x5_hard"),
    (6, "6x6_easy"),
    (8, "6x6_hard"),
    (9, "7x7_daily"),
    (10, "8x8_weekly"),
    (11, "9x9_monthly"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def fetch_puzzle(size_id):
    url = f"https://www.puzzle-skyscrapers.com/?size={size_id}"
    html, task = fetch_task_page(url)
    w_match = re.search(r"puzzleWidth:\s*(\d+)", html)
    h_match = re.search(r"puzzleHeight:\s*(\d+)", html)
    if not (w_match and h_match):
        raise RuntimeError(f"Could not parse puzzle dimensions from {url}")
    return task, int(w_match.group(1)), int(h_match.group(1))


def _fetch_verified_item(size_id, label):
    task, width, height = fetch_puzzle(size_id)
    puzzle = SkyscrapersPuzzle.from_task(task, width=width, height=height)
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"size_id": size_id, "width": width, "height": height, "task": task}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Skyscrapers puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(BUCKETS, _fetch_verified_item, out_path=args.out, target_per_bucket=args.per_bucket)
