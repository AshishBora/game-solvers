"""Benchmark Color Nonogram CP-SAT (V1) across all 15 scraped puzzles and plot results."""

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

from color_nonograms.python_constraint_color_nonograms import (
    ColorNonogramPuzzle,
    SolverVersion,
    solve,
)

DEFAULT_DATA_PATH = Path(__file__).resolve().parent / "data" / "puzzles.json"
DEFAULT_OUT_PNG = Path(__file__).resolve().parent / "color_nonograms_timing.png"


def time_puzzle(item, solver_version=SolverVersion.V1, repeats=5):
    puzzle = ColorNonogramPuzzle.from_dict(item)
    times_ms = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        sol = solve(puzzle, solver_version)
        t1 = time.perf_counter()
        if sol is None:
            raise RuntimeError(f"No solution found for {item['id']}")
        times_ms.append((t1 - t0) * 1000.0)
    return float(np.mean(times_ms))


def benchmark_and_plot(data_path=DEFAULT_DATA_PATH, out_png=DEFAULT_OUT_PNG, repeats=5):
    data = json.loads(Path(data_path).read_text())
    first_bucket = next(iter(data.values()))
    solve(ColorNonogramPuzzle.from_dict(first_bucket[0]), SolverVersion.V1)

    rows = []
    print(f"{'ID':<7} | {'Size':<7} | {'Colors':>6} | {'Mean (ms)':>9}")
    print("-" * 38)
    for bucket, items in data.items():
        for item in items:
            mean_ms = time_puzzle(item, SolverVersion.V1, repeats=repeats)
            cells = item["width"] * item["height"]
            rows.append((cells, item["num_colors"], mean_ms, f"{item['id']} ({item['width']}×{item['height']})"))
            print(f"{item['id']:<7} | {item['width']}x{item['height']:<4} | {item['num_colors']:>6} | {mean_ms:>9.2f}")

    fig, ax = plt.subplots(figsize=(8.8, 5.2), dpi=150)
    xs = [r[0] for r in rows]
    ys = [r[2] for r in rows]
    cs = [r[1] for r in rows]
    sc = ax.scatter(xs, ys, c=cs, cmap="viridis", s=70, alpha=0.85, edgecolors="k", linewidths=0.5, zorder=3)
    cbar = fig.colorbar(sc, ax=ax)
    cbar.set_label("Number of Colors", fontsize=10)
    ax.set_xlabel("Grid Area (width × height cells)", fontsize=11)
    ax.set_ylabel("Time to Solution (ms)", fontsize=11)
    ax.set_title(
        f"Color Nonograms CP-SAT (add_automaton): Solve Time vs. Grid Size & Colors\n"
        f"({len(rows)} scraped puzzles from nonograms.org/nonograms2, {repeats} repeats each)",
        fontsize=12,
        pad=12,
    )
    ax.grid(True, linestyle="--", alpha=0.4, zorder=0)
    ax.set_ylim(bottom=0)
    fig.tight_layout()
    fig.savefig(out_png)
    print(f"\nSaved plot to {out_png}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Benchmark & plot scraped Color Nonograms.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_PNG)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    benchmark_and_plot(data_path=args.data, out_png=args.out, repeats=args.repeats)
