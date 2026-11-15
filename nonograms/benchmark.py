"""CLI benchmark runner for Nonogram puzzle solvers."""

from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.benchmark import run_benchmark_cli
from nonograms.python_constraint_nonograms import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)

PUZZLE_MAP = {
    "5x5": PuzzleVersion.FIVE_BY_FIVE,
    "10x10": PuzzleVersion.TEN_BY_TEN,
}

SOLVER_MAP = {s.name: s for s in SolverVersion}
MATRIX_SOLVERS = [SolverVersion.V2]


if __name__ == "__main__":
    run_benchmark_cli(
        description="Benchmark Nonogram puzzle solvers.",
        puzzle_map=PUZZLE_MAP,
        solver_map=SOLVER_MAP,
        puzzle_loader=get_puzzle,
        solver_fn=solve,
        default_puzzle="5x5",
        default_solver="V2",
        matrix_solvers=MATRIX_SOLVERS,
    )
