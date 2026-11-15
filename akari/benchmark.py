import argparse
import threading
import time

from python_constraint_akari import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)

PUZZLE_MAP = {
    "7x7": PuzzleVersion.SEVEN_BY_SEVEN,
    "10x10": PuzzleVersion.TEN_BY_TEN,
}

SOLVER_MAP = {s.name: s for s in SolverVersion}


def benchmark_run(puzzle_version, solver_version, repeats=5):
    """Benchmark a puzzle/solver pair over `repeats` runs and return average seconds."""
    puzzle = get_puzzle(puzzle_version)
    run_stats = []
    for i in range(repeats):
        start = time.time()
        solution = solve(puzzle, solver_version)
        end = time.time()
        if solution is None:
            raise RuntimeError(f"No solution found for {puzzle_version.name} with {solver_version.name}")
        elapsed = end - start
        print(f"{f'Run {i + 1}:':20}{elapsed:.6f} seconds")
        run_stats.append(elapsed)
    avg = sum(run_stats) / len(run_stats)
    print(f"Average time taken ({puzzle_version.name}, {solver_version.name}): {avg:.6f} seconds")
    return avg


def benchmark_matrix(repeats=5):
    """Run V1, V3, V4, and V5 on 7x7 and 10x10 and print a comparison table."""
    solvers = [SolverVersion.V1, SolverVersion.V3, SolverVersion.V4, SolverVersion.V5]
    results = {}
    for puzzle_key, puzzle_ver in PUZZLE_MAP.items():
        results[puzzle_key] = {}
        for solver_ver in solvers:
            print(f"\n--- {puzzle_key} / {solver_ver.name} (N={repeats}) ---", flush=True)
            results[puzzle_key][solver_ver.name] = benchmark_run(
                puzzle_ver, solver_ver, repeats=repeats
            )

    print("\n" + "=" * 72)
    print(f"Benchmark Matrix (N={repeats}, average seconds)")
    print("=" * 72)
    print(f"{'Solver':<10} | {'7x7 (s)':>12} | {'10x10 (s)':>12} | {'10x10 Speedup vs V1':>20}")
    print("-" * 72)
    v1_10x10 = results["10x10"]["V1"]
    for solver_ver in solvers:
        name = solver_ver.name
        t7 = results["7x7"][name]
        t10 = results["10x10"][name]
        speedup = v1_10x10 / t10 if t10 > 0 else float("inf")
        print(f"{name:<10} | {t7:>12.6f} | {t10:>12.6f} | {speedup:>19.2f}x")
    return results


def run_with_status_updates(puzzle_version, solver_version):
    """Run a single solve with a terminal spinner in a background thread."""

    def secondary_worker(stop_event):
        jumping_beans = ["𓃉𓃉𓃉", "𓃉𓃉∘", "𓃉∘°", "∘°∘", "°∘𓃉", "∘𓃉𓃉"]
        verbs = [
            "Solving...",
            "Thinking...",
            "Trying everything...",
            "Plotting universe takeover...",
            "Releasing hypnodrones...",
            "Akari is the best...",
            "I love this game, maybe a bit too much...",
        ]
        time.sleep(1)
        while not stop_event.is_set():
            for verb in verbs:
                for jumping_bean_iter in jumping_beans:
                    if stop_event.is_set():
                        break
                    print(f"\r {jumping_bean_iter} {verb}", end="", flush=True)
                    stop_event.wait(timeout=0.16)
        print("\r", end="", flush=True)

    puzzle = get_puzzle(puzzle_version)
    stop_signal = threading.Event()
    t_secondary = threading.Thread(
        target=secondary_worker, args=(stop_signal,), daemon=True
    )
    t_primary = threading.Thread(target=solve, args=(puzzle, solver_version))

    t_secondary.start()
    t_primary.start()
    t_primary.join()
    stop_signal.set()
    t_secondary.join()


def parse_args():
    parser = argparse.ArgumentParser(description="Benchmark Akari puzzle solvers.")
    parser.add_argument(
        "--puzzle",
        choices=list(PUZZLE_MAP.keys()),
        default="10x10",
        help="Puzzle size to benchmark (default: 10x10).",
    )
    parser.add_argument(
        "--solver",
        choices=list(SOLVER_MAP.keys()),
        default="V5",
        help="Solver version to benchmark (default: V5).",
    )
    parser.add_argument(
        "--repeats",
        type=int,
        default=5,
        help="Number of benchmark runs (default: 5).",
    )
    parser.add_argument(
        "--spinner",
        action="store_true",
        help="Run a single solve with status spinner instead of benchmark repeats.",
    )
    parser.add_argument(
        "--matrix",
        action="store_true",
        help="Run full benchmark matrix (V1, V3, V4, V5 on 7x7 and 10x10).",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.matrix:
        benchmark_matrix(repeats=args.repeats)
    else:
        puzzle_ver = PUZZLE_MAP[args.puzzle]
        solver_ver = SOLVER_MAP[args.solver]
        if args.spinner:
            run_with_status_updates(puzzle_ver, solver_ver)
        else:
            benchmark_run(puzzle_ver, solver_ver, repeats=args.repeats)
