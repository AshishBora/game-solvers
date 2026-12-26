"""Scrape Hashi puzzles from puzzle-bridges.com."""

import argparse
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.puzzle_loop import fetch_task_page, scrape_buckets
from hashi.python_constraint_hashi import HashiPuzzle, SolverVersion, solve

BUCKETS = [
    (0, "7x7_easy"),
    (2, "7x7_hard"),
    (3, "10x10_easy"),
    (5, "10x10_hard"),
    (6, "15x15_easy"),
    (8, "15x15_hard"),
    (9, "25x25_easy"),
    (11, "25x25_hard"),
    (13, "daily"),
    (12, "weekly"),
    (14, "40x50_monthly"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def _fetch_verified_item(size_id, label):
    url = f"https://www.puzzle-bridges.com/?size={size_id}"
    html, task = fetch_task_page(url)
    w = int(re.search(r"puzzleWidth:\s*(\d+)", html).group(1))
    h = int(re.search(r"puzzleHeight:\s*(\d+)", html).group(1))
    puzzle = HashiPuzzle.from_task(task, width=w, height=h)
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"size_id": size_id, "width": w, "height": h, "task": task}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Hashi puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(BUCKETS, _fetch_verified_item, out_path=args.out, target_per_bucket=args.per_bucket)
