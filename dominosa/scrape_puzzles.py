"""Scrape Dominosa puzzles from puzzle-dominosa.com."""

import argparse
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.puzzle_loop import fetch_task_page, scrape_buckets
from dominosa.python_constraint_dominosa import DominosaPuzzle, SolverVersion, solve

BUCKETS = [
    (6, "4x4"),
    (7, "5x5"),
    (1, "6x6"),
    (8, "7x7"),
    (9, "8x8"),
    (2, "9x9"),
    (3, "15x15"),
    (4, "20x20"),
    (10, "daily"),
    (5, "weekly"),
    (11, "monthly"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def _fetch_verified_item(size_id, label):
    url = f"https://www.puzzle-dominosa.com/?size={size_id}"
    _, task = fetch_task_page(url)
    puzzle = DominosaPuzzle.from_task(task)
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"size_id": size_id, "width": puzzle.width, "height": puzzle.height, "task": task}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Dominosa puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(BUCKETS, _fetch_verified_item, out_path=args.out, target_per_bucket=args.per_bucket)
