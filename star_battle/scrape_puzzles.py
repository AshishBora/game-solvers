"""Scrape Star Battle puzzles across size/difficulty buckets from puzzle-star-battle.com."""

import argparse
from pathlib import Path
import re
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.puzzle_loop import fetch_task_page, scrape_buckets
from star_battle.python_constraint_star_battle import (
    SolverVersion,
    StarBattlePuzzle,
    solve,
)

BUCKETS = [
    (1, "6x6_1_normal"),
    (2, "6x6_1_hard"),
    (3, "8x8_1_normal"),
    (4, "8x8_1_hard"),
    (5, "10x10_2_normal"),
    (6, "10x10_2_hard"),
    (7, "14x14_3_normal"),
    (8, "14x14_3_hard"),
    (9, "17x17_4_daily"),
    (10, "21x21_5_weekly"),
    (11, "25x25_6_monthly"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def fetch_puzzle(size_id):
    url = f"https://www.puzzle-star-battle.com/?size={size_id}"
    html, task = fetch_task_page(url)
    w_match = re.search(r"puzzleWidth:\s*(\d+)", html)
    h_match = re.search(r"puzzleHeight:\s*(\d+)", html)
    s_match = re.search(r"stars:\s*(\d+)", html)
    if not (w_match and h_match):
        raise RuntimeError(f"Could not parse puzzle dimensions from {url}")
    stars = int(s_match.group(1)) if s_match else 1
    return task, int(w_match.group(1)), int(h_match.group(1)), stars


def _fetch_verified_item(size_id, label):
    task, width, height, stars = fetch_puzzle(size_id)
    puzzle = StarBattlePuzzle.from_task(task, width=width, height=height, stars=stars)
    if solve(puzzle, SolverVersion.V1) is None:
        raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
    return {"size_id": size_id, "width": width, "height": height, "stars": stars, "task": task}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Star Battle puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(BUCKETS, _fetch_verified_item, out_path=args.out, target_per_bucket=args.per_bucket)
