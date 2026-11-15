"""Scrape Nonogram puzzles across size buckets from puzzle-nonograms.com."""

import argparse
import json
from pathlib import Path
import re
import sys
import time
import urllib.request

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from nonograms.python_constraint_nonograms import NonogramPuzzle, SolverVersion, solve

BUCKETS = [
    (0, "5x5"),
    (1, "10x10"),
    (2, "15x15"),
    (3, "20x20"),
    (4, "25x25"),
]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def fetch_puzzle(size_id):
    """Fetch one Nonogram puzzle for `size_id` and return `(task, width, height)`."""
    url = f"https://www.puzzle-nonograms.com/?size={size_id}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        html = resp.read().decode("utf-8", errors="replace")

    task_match = re.search(r"task\s*=\s*['\"]([^'\"]+)['\"]", html)
    w_match = re.search(r"puzzleWidth:\s*(\d+)", html)
    h_match = re.search(r"puzzleHeight:\s*(\d+)", html)
    if not (task_match and w_match and h_match):
        raise RuntimeError(f"Could not parse puzzle metadata from {url}")
    return task_match.group(1), int(w_match.group(1)), int(h_match.group(1))


def scrape_buckets(out_path=DEFAULT_DATA_PATH, target_per_bucket=5):
    """Ensure `out_path` has `target_per_bucket` distinct solvable puzzles per bucket."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scraped = json.loads(out_path.read_text()) if out_path.exists() else {}

    for size_id, label in BUCKETS:
        bucket_list = scraped.setdefault(label, [])
        seen_tasks = {item["task"] for item in bucket_list}
        attempts = 0
        while len(bucket_list) < target_per_bucket and attempts < 15:
            attempts += 1
            task, width, height = fetch_puzzle(size_id)
            if task in seen_tasks:
                time.sleep(0.2)
                continue
            puzzle = NonogramPuzzle.from_task(task, width=width, height=height)
            sol = solve(puzzle, SolverVersion.V2)
            if sol is None:
                raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
            seen_tasks.add(task)
            bucket_list.append({
                "size_id": size_id,
                "width": width,
                "height": height,
                "task": task,
            })
            print(f"Added {label} #{len(bucket_list)} ({width}x{height})")
            time.sleep(0.2)

    out_path.write_text(json.dumps(scraped, indent=2))
    total = sum(len(v) for v in scraped.values())
    print(f"Saved {total} puzzles across {len(scraped)} buckets to {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Nonogram puzzles by size.")
    parser.add_argument("--per-bucket", type=int, default=5)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(out_path=args.out, target_per_bucket=args.per_bucket)
