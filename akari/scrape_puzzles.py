"""Scrape Akari puzzles across size/difficulty buckets from puzzle-light-up.com."""

import argparse
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from akari.python_constraint_akari import AkariPuzzle, SolverVersion, solve
from common.puzzle_loop import decode_rle_cells, fetch_task_page, scrape_buckets

BUCKETS = [
    (0, "7x7_easy"),
    (1, "7x7_normal"),
    (2, "7x7_hard"),
    (3, "10x10_easy"),
    (4, "10x10_normal"),
    (5, "10x10_hard"),
    (6, "14x14_easy"),
    (7, "14x14_normal"),
    (8, "14x14_hard"),
    (9, "25x25_easy"),
    (10, "25x25_normal"),
    (11, "25x25_hard"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def decode_task(task):
    """Decode a puzzle-light-up.com run-length `task` string into an n x n grid."""
    cells = decode_rle_cells(task, blank_val=6, extra_map={"B": 5})
    n = int(len(cells) ** 0.5)
    if n * n != len(cells):
        raise ValueError(f"Non-square grid length: {len(cells)}")
    return [cells[r * n : (r + 1) * n] for r in range(n)]


def fetch_puzzle(size_id):
    """Fetch and decode one puzzle for `size_id`."""
    _, task = fetch_task_page(f"https://www.puzzle-light-up.com/?size={size_id}")
    return task, decode_task(task)


def _fetch_verified_item(size_id, label):
    task, grid = fetch_puzzle(size_id)
    if solve(AkariPuzzle(grid), SolverVersion.V5) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"size_id": size_id, "n": len(grid), "task": task, "grid": grid}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Akari puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(
        BUCKETS,
        _fetch_verified_item,
        out_path=args.out,
        target_per_bucket=args.per_bucket,
        max_attempts=10,
    )