"""CLI benchmark runner for Sudoku and Killer Sudoku solvers."""

from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.benchmark import run_benchmark_cli
from sudoku.python_constraint_sudoku import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle_by_version,
    solve,
)

PUZZLE_MAP = {
    "standard": PuzzleVersion.STANDARD,
    "killer": PuzzleVersion.KILLER,
}

SOLVER_MAP = {s.name: s for s in SolverVersion}
MATRIX_SOLVERS = [SolverVersion.V1, SolverVersion.V2]


if __name__ == "__main__":
    run_benchmark_cli(
        description="Benchmark Sudoku and Killer Sudoku solvers.",
        puzzle_map=PUZZLE_MAP,
        solver_map=SOLVER_MAP,
        puzzle_loader=get_puzzle_by_version,
        solver_fn=solve,
        default_puzzle="killer",
        default_solver="V2",
        matrix_solvers=MATRIX_SOLVERS,
    )
