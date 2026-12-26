"""Scrape Nurikabe puzzles from puzzle-nurikabe.com."""

import argparse
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.puzzle_loop import fetch_task_page, scrape_buckets
from nurikabe.python_constraint_nurikabe import NurikabePuzzle, SolverVersion, solve

BUCKETS = [
    (0, "5x5_easy"),
    (6, "5x5_hard"),
    (1, "7x7_easy"),
    (7, "7x7_hard"),
    (2, "10x10_easy"),
    (8, "10x10_hard"),
    (5, "12x12_easy"),
    (9, "12x12_hard"),
    (3, "15x15_easy"),
    (10, "15x15_hard"),
    (4, "20x20_easy"),
    (14, "20x20_hard"),
    (11, "daily"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def _fetch_verified_item(size_id, label):
    url = f"https://www.puzzle-nurikabe.com/?size={size_id}"
    html, task = fetch_task_page(url)
    w = int(re.search(r"puzzleWidth:\s*(\d+)", html).group(1))
    h = int(re.search(r"puzzleHeight:\s*(\d+)", html).group(1))
    puzzle = NurikabePuzzle.from_task(task, width=w, height=h)
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"size_id": size_id, "width": w, "height": h, "task": task}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Nurikabe puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(BUCKETS, _fetch_verified_item, out_path=args.out, target_per_bucket=args.per_bucket)
