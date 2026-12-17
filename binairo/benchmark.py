"""CLI benchmark runner for Binairo puzzle solver."""

from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from binairo.python_constraint_binairo import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)
from common.benchmark import run_benchmark_cli

PUZZLE_MAP = {
    "6x6": PuzzleVersion.SIX_BY_SIX,
    "6x6_alt": PuzzleVersion.EIGHT_BY_EIGHT,
}

SOLVER_MAP = {s.name: s for s in SolverVersion}
MATRIX_SOLVERS = [SolverVersion.V1]


if __name__ == "__main__":
    run_benchmark_cli(
        description="Benchmark Binairo puzzle solver.",
        puzzle_map=PUZZLE_MAP,
        solver_map=SOLVER_MAP,
        puzzle_loader=get_puzzle,
        solver_fn=solve,
        default_puzzle="6x6",
        default_solver="V1",
        matrix_solvers=MATRIX_SOLVERS,
    )