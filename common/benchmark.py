"""Generic benchmarking, matrix comparison, and terminal spinner helpers."""

import argparse
import threading
import time


def benchmark_run(puzzle_loader, solver_fn, puzzle_version, solver_version, repeats=5):
    """Benchmark a puzzle/solver pair over `repeats` runs and return average seconds."""
    puzzle = puzzle_loader(puzzle_version)
    run_stats = []
    for i in range(repeats):
        start = time.time()
        solution = solver_fn(puzzle, solver_version)
        end = time.time()
        if solution is None:
            raise RuntimeError(
                f"No solution found for {puzzle_version.name} with {solver_version.name}"
            )
        elapsed = end - start
        print(f"{f'Run {i + 1}:':20}{elapsed:.6f} seconds")
        run_stats.append(elapsed)
    avg = sum(run_stats) / len(run_stats)
    print(
        f"Average time taken ({puzzle_version.name}, {solver_version.name}): {avg:.6f} seconds"
    )
    return avg


def benchmark_matrix(
    puzzle_map,
    solvers,
    puzzle_loader,
    solver_fn,
    repeats=5,
    baseline_solver=None,
):
    """Run all `solvers` across `puzzle_map` and print a comparison table."""
    results = {}
    puzzle_keys = list(puzzle_map.keys())
    for puzzle_key, puzzle_ver in puzzle_map.items():
        results[puzzle_key] = {}
        for solver_ver in solvers:
            print(f"\n--- {puzzle_key} / {solver_ver.name} (N={repeats}) ---", flush=True)
            results[puzzle_key][solver_ver.name] = benchmark_run(
                puzzle_loader, solver_fn, puzzle_ver, solver_ver, repeats=repeats
            )

    last_puzzle = puzzle_keys[-1]
    base_name = baseline_solver.name if baseline_solver else solvers[0].name
    base_time = results[last_puzzle][base_name]

    col_headers = " | ".join(f"{k + ' (s)':>12}" for k in puzzle_keys)
    speedup_header = f"{last_puzzle} Speedup vs {base_name}"
    width = 13 + 15 * len(puzzle_keys) + len(speedup_header) + 3
    print("\n" + "=" * width)
    print(f"Benchmark Matrix (N={repeats}, average seconds)")
    print("=" * width)
    print(f"{'Solver':<10} | {col_headers} | {speedup_header}")
    print("-" * width)
    for solver_ver in solvers:
        name = solver_ver.name
        times_str = " | ".join(f"{results[k][name]:>12.6f}" for k in puzzle_keys)
        t_last = results[last_puzzle][name]
        speedup = base_time / t_last if t_last > 0 else float("inf")
        print(f"{name:<10} | {times_str} | {speedup:>{len(speedup_header) - 1}.2f}x")
    return results


def run_with_status_updates(target_fn, *args):
    """Run `target_fn(*args)` with a terminal spinner in a background thread."""

    def secondary_worker(stop_event):
        jumping_beans = ["𓃉𓃉𓃉", "𓃉𓃉∘", "𓃉∘°", "∘°∘", "°∘𓃉", "∘𓃉𓃉"]
        verbs = [
            "Solving...",
            "Thinking...",
            "Trying everything...",
            "Plotting universe takeover...",
            "Releasing hypnodrones...",
            "Constraint solving is fun...",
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

    stop_signal = threading.Event()
    t_secondary = threading.Thread(
        target=secondary_worker, args=(stop_signal,), daemon=True
    )
    t_primary = threading.Thread(target=target_fn, args=args)

    t_secondary.start()
    t_primary.start()
    t_primary.join()
    stop_signal.set()
    t_secondary.join()


def run_benchmark_cli(
    description,
    puzzle_map,
    solver_map,
    puzzle_loader,
    solver_fn,
    default_puzzle,
    default_solver,
    matrix_solvers=None,
):
    """Parse CLI args and run single benchmark, matrix, or spinner."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--puzzle",
        choices=list(puzzle_map.keys()),
        default=default_puzzle,
        help=f"Puzzle to benchmark (default: {default_puzzle}).",
    )
    parser.add_argument(
        "--solver",
        choices=list(solver_map.keys()),
        default=default_solver,
        help=f"Solver version to benchmark (default: {default_solver}).",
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
        help="Run full benchmark matrix across puzzles and solvers.",
    )
    args = parser.parse_args()

    if args.matrix:
        solvers = matrix_solvers or list(solver_map.values())
        benchmark_matrix(
            puzzle_map,
            solvers,
            puzzle_loader,
            solver_fn,
            repeats=args.repeats,
            baseline_solver=solvers[0],
        )
    else:
        puzzle_ver = puzzle_map[args.puzzle]
        solver_ver = solver_map[args.solver]
        if args.spinner:
            puzzle = puzzle_loader(puzzle_ver)
            run_with_status_updates(solver_fn, puzzle, solver_ver)
        else:
            benchmark_run(
                puzzle_loader, solver_fn, puzzle_ver, solver_ver, repeats=args.repeats
            )
