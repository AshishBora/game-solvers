"""CLI benchmark runner for Akari puzzle solvers."""

from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from akari.python_constraint_akari import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)
from common.benchmark import run_benchmark_cli

PUZZLE_MAP = {
    "7x7": PuzzleVersion.SEVEN_BY_SEVEN,
    "10x10": PuzzleVersion.TEN_BY_TEN,
}

SOLVER_MAP = {s.name: s for s in SolverVersion}
MATRIX_SOLVERS = [SolverVersion.V1, SolverVersion.V3, SolverVersion.V4, SolverVersion.V5]


if __name__ == "__main__":
    run_benchmark_cli(
        description="Benchmark Akari puzzle solvers.",
        puzzle_map=PUZZLE_MAP,
        solver_map=SOLVER_MAP,
        puzzle_loader=get_puzzle,
        solver_fn=solve,
        default_puzzle="10x10",
        default_solver="V5",
        matrix_solvers=MATRIX_SOLVERS,
    )
