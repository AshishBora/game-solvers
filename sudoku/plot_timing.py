"""Benchmark Sudoku V2 (CP-SAT) across scraped difficulty buckets and plot results."""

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

from sudoku.python_constraint_sudoku import (
    KillerSudokuPuzzle,
    SolverVersion,
    SudokuPuzzle,
    solve,
)

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"
DEFAULT_OUT_PNG = Path(__file__).resolve().parent / "sudoku_v2_timing.png"

CLASSIC_BUCKETS = [
    ("easy", "Easy"),
    ("medium", "Medium"),
    ("hard", "Hard"),
    ("expert", "Expert"),
    ("evil", "Master"),
    ("extreme", "Extreme"),
]
KILLER_BUCKETS = [
    ("easy", "Easy"),
    ("medium", "Medium"),
    ("hard", "Hard"),
    ("expert", "Expert"),
]


def build_puzzle(mode, entry):
    if mode == "classic":
        return SudokuPuzzle(entry["grid"])
    cages = [(s, [tuple(c) for c in coords]) for s, coords in entry["cages"]]
    return KillerSudokuPuzzle(entry["grid"], cages)


def time_puzzle(mode, entry, repeats=5):
    """Return mean V2 CP-SAT solve time in milliseconds over `repeats` runs."""
    puzzle = build_puzzle(mode, entry)
    times_ms = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        sol = solve(puzzle, SolverVersion.V2)
        t1 = time.perf_counter()
        if sol is None:
            raise RuntimeError("No solution found")
        times_ms.append((t1 - t0) * 1000.0)
    return float(np.mean(times_ms))


def benchmark_and_plot(data_path=DEFAULT_DATA_PATH, out_png=DEFAULT_OUT_PNG, repeats=5):
    data = json.loads(Path(data_path).read_text())

    # Warmup OR-Tools CP-SAT
    solve(build_puzzle("classic", data["classic"]["easy"][0]), SolverVersion.V2)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=150, sharey=False)
    panels = [
        ("classic", CLASSIC_BUCKETS, "Classic Sudoku (6 buckets)", "#1f77b4", axes[0]),
        ("killer", KILLER_BUCKETS, "Killer Sudoku (4 buckets)", "#d62728", axes[1]),
    ]

    print(f"{'Mode':<8} {'Bucket':<8} | {'P1 (ms)':>8} | {'P2 (ms)':>8} | {'P3 (ms)':>8} | {'Mean (ms)':>9}")
    print("-" * 64)

    for mode, buckets, title, color, ax in panels:
        means = []
        x_pos = np.arange(len(buckets))
        for idx, (diff, display_name) in enumerate(buckets):
            times = [time_puzzle(mode, entry, repeats=repeats) for entry in data[mode][diff]]
            mean_ms = float(np.mean(times))
            means.append(mean_ms)
            print(
                f"{mode:<8} {display_name:<8} | {times[0]:>8.2f} | {times[1]:>8.2f} | "
                f"{times[2]:>8.2f} | {mean_ms:>9.2f}"
            )
            ax.scatter(
                np.full(len(times), idx),
                times,
                color=color,
                alpha=0.45,
                s=40,
                zorder=3,
            )

        ax.plot(
            x_pos,
            means,
            color=color,
            marker="o",
            linewidth=2.0,
            markersize=7,
            label="Bucket mean",
            zorder=4,
        )
        ax.set_xticks(x_pos)
        ax.set_xticklabels([display_name for _, display_name in buckets])
        ax.set_title(title, fontsize=11)
        ax.set_xlabel("Difficulty", fontsize=10)
        ax.set_ylabel("Time to Solution (ms)", fontsize=10)
        ax.set_ylim(bottom=0)
        ax.grid(True, linestyle="--", alpha=0.4, zorder=0)
        ax.legend(frameon=True, fontsize=9)

    fig.suptitle(
        f"Sudoku CP-SAT (V2): Time to Solution vs. Difficulty (30 scraped puzzles, {repeats} repeats each)",
        fontsize=12,
        y=1.02,
    )
    fig.tight_layout()
    fig.savefig(out_png, bbox_inches="tight")
    print(f"\nSaved plot to {out_png}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Benchmark & plot scraped Sudoku puzzles.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_PNG)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    benchmark_and_plot(data_path=args.data, out_png=args.out, repeats=args.repeats)
