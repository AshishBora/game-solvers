"""Scrape Futoshiki puzzles across size/difficulty buckets from puzzle-futoshiki.com."""

import argparse
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.puzzle_loop import fetch_task_page, scrape_buckets
from futoshiki.python_constraint_futoshiki import (
    FutoshikiPuzzle,
    SolverVersion,
    solve,
)

BUCKETS = [
    ("/futoshiki-4x4-easy/", "4x4_easy"),
    ("/futoshiki-5x5-easy/", "5x5_easy"),
    ("/futoshiki-5x5-hard/", "5x5_hard"),
    ("/futoshiki-7x7-easy/", "7x7_easy"),
    ("/futoshiki-7x7-hard/", "7x7_hard"),
    ("/futoshiki-9x9-easy/", "9x9_easy"),
    ("/futoshiki-9x9-hard/", "9x9_hard"),
    ("/daily-futoshiki/", "11x11_daily"),
    ("/weekly-futoshiki/", "13x13_weekly"),
    ("/monthly-futoshiki/", "15x15_monthly"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def fetch_puzzle(path):
    url = f"https://www.puzzle-futoshiki.com{path}"
    html, task = fetch_task_page(url)
    w_match = re.search(r"puzzleWidth:\s*(\d+)", html)
    h_match = re.search(r"puzzleHeight:\s*(\d+)", html)
    if not (w_match and h_match):
        raise RuntimeError(f"Could not parse puzzle dimensions from {url}")
    return task, int(w_match.group(1)), int(h_match.group(1))


def _fetch_verified_item(path, label):
    task, width, height = fetch_puzzle(path)
    puzzle = FutoshikiPuzzle.from_task(task, width=width, height=height)
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"path": path, "width": width, "height": height, "task": task}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Futoshiki puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(BUCKETS, _fetch_verified_item, out_path=args.out, target_per_bucket=args.per_bucket)
