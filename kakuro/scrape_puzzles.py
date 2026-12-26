"""Scrape Kakuro puzzles from puzzle-kakuro.com."""

import argparse
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.puzzle_loop import fetch_task_page, scrape_buckets
from kakuro.python_constraint_kakuro import KakuroPuzzle, SolverVersion, solve

BUCKETS = [
    (0, "6x6_easy"),
    (2, "6x6_hard"),
    (3, "10x10_easy"),
    (5, "10x10_hard"),
    (6, "16x16_easy"),
    (8, "16x16_hard"),
    (9, "20x20_easy"),
    (11, "20x20_hard"),
    (12, "30x30_easy"),
    (14, "30x30_hard"),
    (17, "monthly"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def fetch_puzzle(size_id):
    url = f"https://www.puzzle-kakuro.com/?size={size_id}"
    html, task = fetch_task_page(url)
    w = int(re.search(r"puzzleWidth:\s*(\d+)", html).group(1))
    h = int(re.search(r"puzzleHeight:\s*(\d+)", html).group(1))
    return task, w, h


def _fetch_verified_item(size_id, label):
    task, width, height = fetch_puzzle(size_id)
    puzzle = KakuroPuzzle.from_task(task, width=width, height=height)
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"size_id": size_id, "width": width, "height": height, "task": task}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Kakuro puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(BUCKETS, _fetch_verified_item, out_path=args.out, target_per_bucket=args.per_bucket)
