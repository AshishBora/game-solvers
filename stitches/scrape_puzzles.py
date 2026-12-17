"""Scrape Stitches puzzles across size/difficulty buckets from puzzle-stitches.com."""

import argparse
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.puzzle_loop import fetch_task_page, scrape_buckets
from stitches.python_constraint_stitches import SolverVersion, StitchesPuzzle, solve

BUCKETS = [
    (0, "5x5_1_normal"),
    (1, "5x5_1_hard"),
    (2, "7x7_1_normal"),
    (3, "7x7_1_hard"),
    (6, "10x10_1_normal"),
    (7, "10x10_1_hard"),
    (12, "15x15_1_normal"),
    (13, "15x15_1_hard"),
    (15, "15x15_3_hard"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def fetch_puzzle(size_id):
    url = f"https://www.puzzle-stitches.com/?size={size_id}"
    html, task = fetch_task_page(url)
    w_match = re.search(r"puzzleWidth:\s*(\d+)", html)
    h_match = re.search(r"puzzleHeight:\s*(\d+)", html)
    s_match = re.search(r"stitches:\s*(\d+)", html)
    if not (w_match and h_match):
        raise RuntimeError(f"Could not parse puzzle dimensions from {url}")
    stitches_per_pair = int(s_match.group(1)) if s_match else 1
    return task, int(w_match.group(1)), int(h_match.group(1)), stitches_per_pair


def _fetch_verified_item(size_id, label):
    task, width, height, stitches_per_pair = fetch_puzzle(size_id)
    puzzle = StitchesPuzzle.from_task(
        task, width=width, height=height, stitches_per_pair=stitches_per_pair
    )
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {
        "size_id": size_id,
        "width": width,
        "height": height,
        "stitches": stitches_per_pair,
        "task": task,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Stitches puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(
        BUCKETS,
        _fetch_verified_item,
        out_path=args.out,
        target_per_bucket=args.per_bucket,
    )
