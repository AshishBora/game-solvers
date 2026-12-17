"""Benchmark Square Jam CP-SAT (V1) across scraped buckets and plot results."""

import argparse
import json
from pathlib import Path
import sys
import time

import matplotlib.pyplot as plt
import numpy as np

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from square_jam.python_constraint_square_jam import (
    SolverVersion,
    SquareJamPuzzle,
    solve,
)

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"
DEFAULT_OUT_PNG = Path(__file__).resolve().parent / "square_jam_timing.png"

BUCKETS = [
    ("8x8_easy", "8×8\nEasy"),
    ("8x8_hard", "8×8\nHard"),
    ("10x10_easy", "10×10\nEasy"),
    ("10x10_hard", "10×10\nHard"),
    ("15x15_easy", "15×15\nEasy"),
    ("15x15_hard", "15×15\nHard"),
    ("20x20_easy", "20×20\nEasy"),
]


def time_puzzle(item, solver_version=SolverVersion.V1, repeats=5):
    puzzle = SquareJamPuzzle.from_task(
        item["task"], width=item["width"], height=item["height"]
    )
    times_ms = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        sol = solve(puzzle, solver_version)
        t1 = time.perf_counter()
        if sol is None:
            raise RuntimeError("No solution found")
        times_ms.append((t1 - t0) * 1000.0)
    return float(np.mean(times_ms))


def benchmark_and_plot(data_path=DEFAULT_DATA_PATH, out_png=DEFAULT_OUT_PNG, repeats=5):
    data = json.loads(Path(data_path).read_text())
    first = data["8x8_easy"][0]
    solve(
        SquareJamPuzzle.from_task(first["task"], width=first["width"], height=first["height"]),
        SolverVersion.V1,
    )

    fig, ax = plt.subplots(figsize=(8.8, 5.2), dpi=150)
    x_positions = np.arange(len(BUCKETS))
    means = []

    print(f"{'Bucket':<14} | {'Min (ms)':>8} | {'Max (ms)':>8} | {'Mean (ms)':>9}")
    print("-" * 48)

    for idx, (key, _) in enumerate(BUCKETS):
        puzzle_times = [
            time_puzzle(item, SolverVersion.V1, repeats=repeats)
            for item in data[key]
        ]
        mean_ms = float(np.mean(puzzle_times))
        means.append(mean_ms)
        print(f"{key:<14} | {min(puzzle_times):>8.2f} | {max(puzzle_times):>8.2f} | {mean_ms:>9.2f}")
        ax.scatter(
            np.full(len(puzzle_times), x_positions[idx]),
            puzzle_times,
            color="#1f77b4",
            alpha=0.45,
            s=36,
            zorder=3,
        )

    ax.plot(x_positions, means, color="#1f77b4", marker="o", linewidth=2.0, markersize=7, zorder=4)
    ax.set_xticks(x_positions)
    ax.set_xticklabels([lbl for _, lbl in BUCKETS], fontsize=9)
    ax.set_ylabel("Time to Solution (ms)", fontsize=11)
    total_puzzles = sum(len(data[k]) for k, _ in BUCKETS)
    ax.set_title(
        f"Square Jam CP-SAT: Time to Solution across Size & Difficulty\n"
        f"({total_puzzles} scraped puzzles, {repeats} repeats each)",
        fontsize=12,
        pad=12,
    )
    ax.grid(True, linestyle="--", alpha=0.4, zorder=0)
    ax.set_ylim(bottom=0)
    fig.tight_layout()
    fig.savefig(out_png)
    print(f"\nSaved plot to {out_png}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Benchmark & plot scraped Square Jam puzzles.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_PNG)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    benchmark_and_plot(data_path=args.data, out_png=args.out, repeats=args.repeats)
