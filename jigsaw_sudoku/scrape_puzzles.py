"""Scrape Jigsaw Sudoku puzzles from puzzle-jigsaw-sudoku.com."""

import argparse
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.puzzle_loop import fetch_task_page, scrape_buckets
from jigsaw_sudoku.python_constraint_jigsaw_sudoku import (
    JigsawSudokuPuzzle,
    SolverVersion,
    solve,
)

BUCKETS = [
    (0, "5x5_easy"),
    (2, "5x5_hard"),
    (3, "7x7_easy"),
    (5, "7x7_hard"),
    (6, "9x9_easy"),
    (8, "9x9_hard"),
    (9, "10x10_daily"),
    (10, "12x12_weekly"),
    (11, "14x14_monthly"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def fetch_puzzle(size_id):
    url = f"https://www.puzzle-jigsaw-sudoku.com/?size={size_id}"
    html, task = fetch_task_page(url)
    w = int(re.search(r"puzzleWidth:\s*(\d+)", html).group(1))
    h = int(re.search(r"puzzleHeight:\s*(\d+)", html).group(1))
    return task, w, h


def _fetch_verified_item(size_id, label):
    task, width, height = fetch_puzzle(size_id)
    puzzle = JigsawSudokuPuzzle.from_task(task, width=width, height=height)
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"size_id": size_id, "width": width, "height": height, "task": task}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Jigsaw Sudoku puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(BUCKETS, _fetch_verified_item, out_path=args.out, target_per_bucket=args.per_bucket)
