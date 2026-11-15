"""Benchmark Nonogram V2 (CP-SAT DFA) across scraped size buckets and plot results."""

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

from nonograms.python_constraint_nonograms import NonogramPuzzle, SolverVersion, solve

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"
DEFAULT_OUT_PNG = Path(__file__).resolve().parent / "nonograms_v2_timing.png"

SIZES = [5, 10, 15, 20, 25]


def time_puzzle(item, solver_version=SolverVersion.V2, repeats=5):
    """Return mean solve time in milliseconds over `repeats` runs."""
    puzzle = NonogramPuzzle.from_task(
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
    """Benchmark all scraped size buckets with V2 and save timing plot to `out_png`."""
    data = json.loads(Path(data_path).read_text())

    # Warmup OR-Tools CP-SAT so first-call overhead doesn't skew 5x5
    first = data["5x5"][0]
    solve(
        NonogramPuzzle.from_task(first["task"], width=first["width"], height=first["height"]),
        SolverVersion.V2,
    )

    fig, ax = plt.subplots(figsize=(8.5, 5.2), dpi=150)
    x_positions = np.arange(len(SIZES))
    bucket_means = []

    print(f"{'Size':<8} | {'Min (ms)':>8} | {'Max (ms)':>8} | {'Mean (ms)':>9}")
    print("-" * 42)

    for idx, n in enumerate(SIZES):
        key = f"{n}x{n}"
        puzzle_times = [
            time_puzzle(item, SolverVersion.V2, repeats=repeats)
            for item in data[key]
        ]
        mean_ms = float(np.mean(puzzle_times))
        bucket_means.append(mean_ms)
        print(
            f"{key:<8} | {min(puzzle_times):>8.2f} | {max(puzzle_times):>8.2f} | {mean_ms:>9.2f}"
        )
        x_pts = np.full(len(puzzle_times), x_positions[idx])
        ax.scatter(
            x_pts,
            puzzle_times,
            color="#1f77b4",
            marker="o",
            alpha=0.45,
            s=40,
            zorder=3,
        )

    ax.plot(
        x_positions,
        bucket_means,
        color="#1f77b4",
        marker="o",
        linewidth=2.2,
        markersize=7,
        label="V2 CP-SAT (bucket mean)",
        zorder=4,
    )

    ax.set_xticks(x_positions)
    ax.set_xticklabels([f"{n}×{n}\n({n * n} cells)" for n in SIZES])
    ax.set_xlabel("Puzzle Size", fontsize=11)
    ax.set_ylabel("Time to Solution (ms)", fontsize=11)
    total_puzzles = sum(len(data[f"{n}x{n}"]) for n in SIZES)
    ax.set_title(
        f"Nonograms CP-SAT (V2, add_automaton): Time to Solution vs. Puzzle Size\n"
        f"({total_puzzles} scraped puzzles, {repeats} repeats each)",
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
    parser = argparse.ArgumentParser(description="Benchmark & plot scraped Nonogram puzzles.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_PNG)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    benchmark_and_plot(data_path=args.data, out_png=args.out, repeats=args.repeats)
