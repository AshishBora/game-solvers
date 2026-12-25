"""Benchmark Futoshiki CP-SAT (V1) across scraped buckets and plot results."""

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

from futoshiki.python_constraint_futoshiki import FutoshikiPuzzle, SolverVersion, solve

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"
DEFAULT_OUT_PNG = Path(__file__).resolve().parent / "futoshiki_timing.png"


def time_puzzle(item, solver_version=SolverVersion.V1, repeats=5):
    puzzle = FutoshikiPuzzle.from_task(item["task"], width=item["width"], height=item["height"])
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
    first = next(iter(data.values()))[0]
    solve(FutoshikiPuzzle.from_task(first["task"], first["width"], first["height"]), SolverVersion.V1)

    fig, ax = plt.subplots(figsize=(11.0, 5.4), dpi=150)
    keys = list(data.keys())
    x_positions = np.arange(len(keys))
    means = []

    print(f"{'Bucket':<16} | {'Min (ms)':>9} | {'Max (ms)':>9} | {'Mean (ms)':>9}")
    print("-" * 54)
    for idx, key in enumerate(keys):
        times = [time_puzzle(item, SolverVersion.V1, repeats=repeats) for item in data[key]]
        means.append(float(np.mean(times)))
        print(f"{key:<16} | {min(times):>9.2f} | {max(times):>9.2f} | {means[-1]:>9.2f}")
        ax.scatter(np.full(len(times), x_positions[idx]), times, color="#1f77b4", alpha=0.45, s=36, zorder=3)

    ax.plot(x_positions, means, color="#1f77b4", marker="o", linewidth=2.0, markersize=7, zorder=4)
    ax.set_xticks(x_positions)
    ax.set_xticklabels([k.replace("_", "\n") for k in keys], fontsize=8)
    ax.set_ylabel("Time to Solution (ms)", fontsize=11)
    total_puzzles = sum(len(v) for v in data.values())
    ax.set_title(
        f"Futoshiki CP-SAT: Time to Solution across Size & Difficulty\n"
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
    parser = argparse.ArgumentParser(description="Benchmark & plot scraped Futoshiki puzzles.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_PNG)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    benchmark_and_plot(data_path=args.data, out_png=args.out, repeats=args.repeats)
