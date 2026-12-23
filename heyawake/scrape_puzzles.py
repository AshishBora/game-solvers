"""Scrape Heyawake puzzles across size/difficulty buckets from puzzle-heyawake.com."""

import argparse
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.puzzle_loop import fetch_task_page, scrape_buckets
from heyawake.python_constraint_heyawake import HeyawakePuzzle, SolverVersion, solve

BUCKETS = [
    (0, "6x6_easy"),
    (1, "6x6_normal"),
    (2, "6x6_hard"),
    (3, "8x8_easy"),
    (4, "8x8_normal"),
    (5, "8x8_hard"),
    (6, "10x10_easy"),
    (7, "10x10_normal"),
    (8, "10x10_hard"),
    (9, "15x15_easy"),
    (10, "15x15_normal"),
    (11, "15x15_hard"),
    (12, "20x20_easy"),
    (13, "20x20_normal"),
    (14, "20x20_hard"),
    (15, "25x25_daily"),
    (16, "weekly"),
    (17, "monthly"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def fetch_puzzle(size_id):
    """Fetch one Heyawake puzzle for `size_id` and return `(task, width, height)`."""
    url = f"https://www.puzzle-heyawake.com/?size={size_id}"
    html, task = fetch_task_page(url)
    w_match = re.search(r"puzzleWidth:\s*(\d+)", html)
    h_match = re.search(r"puzzleHeight:\s*(\d+)", html)
    if not (w_match and h_match):
        raise RuntimeError(f"Could not parse puzzle dimensions from {url}")
    return task, int(w_match.group(1)), int(h_match.group(1))


def _fetch_verified_item(size_id, label):
    task, width, height = fetch_puzzle(size_id)
    puzzle = HeyawakePuzzle.from_task(task, width=width, height=height)
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"size_id": size_id, "width": width, "height": height, "task": task}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Heyawake puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(
        BUCKETS,
        _fetch_verified_item,
        out_path=args.out,
        target_per_bucket=args.per_bucket,
    )
