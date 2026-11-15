"""Scrape Classic and Killer Sudoku puzzles across difficulty buckets from sudoku.com."""

import argparse
import json
from pathlib import Path
import sys
import time
import urllib.request

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.grid import get_cell_id
from sudoku.python_constraint_sudoku import (
    KillerSudokuPuzzle,
    SolverVersion,
    SudokuPuzzle,
    solve,
)

# Matches UI order on sudoku.com (`evil` is displayed as "Master")
CLASSIC_BUCKETS = ["easy", "medium", "hard", "expert", "evil", "extreme"]
KILLER_BUCKETS = ["easy", "medium", "hard", "expert"]

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"


def fetch_puzzle(mode, difficulty):
    """Fetch one puzzle JSON payload from sudoku.com for `mode` and `difficulty`."""
    if mode == "classic":
        url = f"https://sudoku.com/api/v2/level/{difficulty}"
    elif mode == "killer":
        url = f"https://sudoku.com/api/level/{difficulty}?mode=killer"
    else:
        raise ValueError(f"Unknown mode: {mode}")

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "X-Requested-With": "XMLHttpRequest",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def to_grid(flat_str):
    vals = [int(ch) for ch in flat_str]
    return [vals[r * 9 : (r + 1) * 9] for r in range(9)]


def to_cages(raw_cages, solution_str):
    sol_vals = [int(ch) for ch in solution_str]
    cages = []
    for cell_indices in raw_cages:
        cage_sum = sum(sol_vals[idx] for idx in cell_indices)
        coords = [[idx // 9, idx % 9] for idx in cell_indices]
        cages.append([cage_sum, coords])
    return cages


def scrape_mode(mode, buckets, target_per_bucket=3):
    result = {}
    for diff in buckets:
        items = []
        seen_ids = set()
        attempts = 0
        while len(items) < target_per_bucket and attempts < 15:
            attempts += 1
            data = fetch_puzzle(mode, diff)
            pid = data["id"]
            if pid in seen_ids:
                time.sleep(0.2)
                continue
            seen_ids.add(pid)

            grid = to_grid(data["mission"])
            if mode == "classic":
                puzzle = SudokuPuzzle(grid)
                cages = None
            else:
                cages = to_cages(data["cages"], data["solution"])
                puzzle = KillerSudokuPuzzle(
                    grid, [(s, [tuple(c) for c in coords]) for s, coords in cages]
                )

            sol = solve(puzzle, SolverVersion.V2)
            if sol is None:
                raise RuntimeError(f"Unsolvable {mode}/{diff} id={pid}")
            expected_grid = to_grid(data["solution"])
            actual_grid = [
                [sol[get_cell_id(i, j)] for j in range(9)] for i in range(9)
            ]
            if actual_grid != expected_grid:
                raise RuntimeError(f"Solution mismatch on {mode}/{diff} id={pid}")

            entry = {
                "id": pid,
                "difficulty": diff,
                "win_rate": data.get("win_rate"),
                "grid": grid,
                "solution": expected_grid,
            }
            if cages is not None:
                entry["cages"] = cages
            items.append(entry)
            print(f"Added {mode} {diff} #{len(items)} (id={pid})")
            time.sleep(0.2)
        result[diff] = items
    return result


def scrape_all(out_path=DEFAULT_DATA_PATH, target_per_bucket=3):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scraped = {
        "classic": scrape_mode("classic", CLASSIC_BUCKETS, target_per_bucket),
        "killer": scrape_mode("killer", KILLER_BUCKETS, target_per_bucket),
    }
    out_path.write_text(json.dumps(scraped, indent=2))
    total = sum(len(v) for m in scraped.values() for v in m.values())
    print(f"Saved {total} puzzles to {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape Sudoku puzzles from sudoku.com.")
    parser.add_argument("--per-bucket", type=int, default=3)
    parser.add_argument("--out", type=Path, default=DEFAULT_DATA_PATH)
    args = parser.parse_args()
    scrape_all(out_path=args.out, target_per_bucket=args.per_bucket)
