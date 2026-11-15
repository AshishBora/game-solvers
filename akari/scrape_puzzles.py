"""Scrape Akari puzzles across size/difficulty buckets from puzzle-light-up.com."""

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

from akari.python_constraint_akari import AkariPuzzle, SolverVersion, solve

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
    cells = []
    for ch in task:
        if "a" <= ch <= "z":
            cells.extend([6] * (ord(ch) - ord("a") + 1))
        elif ch == "B":
            cells.append(5)
        elif ch in "01234":
            cells.append(int(ch))
        else:
            raise ValueError(f"Unknown task char: {ch!r}")
    n = int(len(cells) ** 0.5)
    if n * n != len(cells):
        raise ValueError(f"Non-square grid length: {len(cells)}")
    return [cells[r * n : (r + 1) * n] for r in range(n)]


def fetch_puzzle(size_id):
    """Fetch and decode one puzzle for `size_id`."""
    url = f"https://www.puzzle-light-up.com/?size={size_id}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        html = resp.read().decode("utf-8", errors="replace")
    task_match = re.search(r"task\s*=\s*['\"]([^'\"]+)['\"]", html)
    if not task_match:
        raise RuntimeError(f"Could not find task in {url}")
    task = task_match.group(1)
    return task, decode_task(task)


def scrape_buckets(out_path=DEFAULT_DATA_PATH, target_per_bucket=3):
    """Ensure `out_path` has `target_per_bucket` distinct solvable puzzles per bucket."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scraped = json.loads(out_path.read_text()) if out_path.exists() else {}

    for size_id, label in BUCKETS:
        bucket_list = scraped.setdefault(label, [])
        seen_tasks = {item["task"] for item in bucket_list}
        attempts = 0
        while len(bucket_list) < target_per_bucket and attempts < 10:
            attempts += 1
            task, grid = fetch_puzzle(size_id)
            if task in seen_tasks:
                time.sleep(0.2)
                continue
            sol = solve(AkariPuzzle(grid), SolverVersion.V5)
            if sol is None:
                raise RuntimeError(f"Scraped unsolvable puzzle in {label}")
            seen_tasks.add(task)
            bucket_list.append({
                "size_id": size_id,
                "n": len(grid),
                "task": task,
                "grid": grid,
            })
            print(f"Added {label} #{len(bucket_list)} (n={len(grid)})")
            time.sleep(0.2)

    out_path.write_text(json.dumps(scraped, indent=2))
    total = sum(len(v) for v in scraped.values())
    print(f"Saved {total} puzzles across {len(scraped)} buckets to {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Akari puzzles by bucket.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_buckets(out_path=args.out, target_per_bucket=args.per_bucket)
