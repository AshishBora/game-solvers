"""Benchmark Akari V5 (CP-SAT) across scraped size/difficulty buckets and plot results."""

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

from akari.python_constraint_akari import AkariPuzzle, SolverVersion, solve

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"
DEFAULT_OUT_PNG = Path(__file__).resolve().parent / "akari_v5_timing.png"

SIZES = [7, 10, 14, 25]
DIFFICULTIES = ["easy", "normal", "hard"]
COLORS = {"easy": "#2ca02c", "normal": "#1f77b4", "hard": "#d62728"}
MARKERS = {"easy": "o", "normal": "s", "hard": "^"}


def time_puzzle(grid, solver_version=SolverVersion.V5, repeats=5):
    """Return mean solve time in milliseconds over `repeats` runs."""
    puzzle = AkariPuzzle(grid)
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
    """Benchmark all scraped buckets with V5 and save timing plot to `out_png`."""
    data = json.loads(Path(data_path).read_text())

    # Warmup OR-Tools CP-SAT so first-call overhead doesn't skew 7x7_easy
    solve(AkariPuzzle(data["7x7_easy"][0]["grid"]), SolverVersion.V5)

    fig, ax = plt.subplots(figsize=(8.5, 5.2), dpi=150)
    x_positions = np.arange(len(SIZES))
    offsets = {"easy": -0.12, "normal": 0.0, "hard": 0.12}

    print(f"{'Bucket':<14} | {'P1 (ms)':>8} | {'P2 (ms)':>8} | {'P3 (ms)':>8} | {'Mean (ms)':>9}")
    print("-" * 60)

    for diff in DIFFICULTIES:
        bucket_means = []
        for idx, n in enumerate(SIZES):
            key = f"{n}x{n}_{diff}"
            puzzle_times = [
                time_puzzle(item["grid"], SolverVersion.V5, repeats=repeats)
                for item in data[key]
            ]
            mean_ms = float(np.mean(puzzle_times))
            bucket_means.append(mean_ms)
            print(
                f"{key:<14} | {puzzle_times[0]:>8.2f} | {puzzle_times[1]:>8.2f} | "
                f"{puzzle_times[2]:>8.2f} | {mean_ms:>9.2f}"
            )
            x_pts = np.full(len(puzzle_times), x_positions[idx] + offsets[diff])
            ax.scatter(
                x_pts,
                puzzle_times,
                color=COLORS[diff],
                marker=MARKERS[diff],
                alpha=0.45,
                s=36,
                zorder=3,
            )

        ax.plot(
            x_positions + offsets[diff],
            bucket_means,
            color=COLORS[diff],
            marker=MARKERS[diff],
            linewidth=2.0,
            markersize=7,
            label=f"{diff.capitalize()} (bucket mean)",
            zorder=4,
        )

    ax.set_xticks(x_positions)
    ax.set_xticklabels([f"{n}×{n}\n({n * n} cells)" for n in SIZES])
    ax.set_xlabel("Puzzle Size", fontsize=11)
    ax.set_ylabel("Time to Solution (ms)", fontsize=11)
    ax.set_title(
        f"Akari CP-SAT (V5): Time to Solution vs. Puzzle Size & Difficulty\n"
        f"(36 scraped puzzles, 3 per bucket, {repeats} repeats each)",
        fontsize=12,
        pad=12,
    )
    ax.grid(True, linestyle="--", alpha=0.4, zorder=0)
    ax.set_ylim(bottom=0)
    ax.legend(frameon=True, fontsize=10)
    fig.tight_layout()
    fig.savefig(out_png)
    print(f"\nSaved plot to {out_png}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Benchmark & plot scraped Akari puzzles.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_PNG)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    benchmark_and_plot(data_path=args.data, out_png=args.out, repeats=args.repeats)
