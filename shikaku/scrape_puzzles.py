"""Scrape Shikaku puzzles from puzzle-shikaku.com."""

import argparse
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.puzzle_loop import fetch_task_page, scrape_buckets
from shikaku.python_constraint_shikaku import ShikakuPuzzle, SolverVersion, solve

BUCKETS = [
    (0, "5x5"),
    (1, "7x7"),
    (2, "10x10"),
    (3, "15x15"),
    (4, "20x20"),
    (5, "25x25"),
    (7, "daily"),
    (6, "weekly"),
    (8, "40x50_monthly"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def _fetch_verified_item(size_id, label):
    url = f"https://www.puzzle-shikaku.com/?size={size_id}"
    html, task = fetch_task_page(url)
    w = int(re.search(r"puzzleWidth:\s*(\d+)", html).group(1))
    h = int(re.search(r"puzzleHeight:\s*(\d+)", html).group(1))
    puzzle = ShikakuPuzzle.from_task(task, width=w, height=h)
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"size_id": size_id, "width": w, "height": h, "task": task}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Shikaku puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(BUCKETS, _fetch_verified_item, out_path=args.out, target_per_bucket=args.per_bucket)
