"""CLI benchmark runner for Minesweeper puzzle solver."""

from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.benchmark import run_benchmark_cli
from minesweeper.python_constraint_minesweeper import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)

PUZZLE_MAP = {"5x5": PuzzleVersion.FIVE_BY_FIVE}
SOLVER_MAP = {s.name: s for s in SolverVersion}

if __name__ == "__main__":
    run_benchmark_cli(
        description="Benchmark Minesweeper puzzle solver.",
        puzzle_map=PUZZLE_MAP,
        solver_map=SOLVER_MAP,
        puzzle_loader=get_puzzle,
        solver_fn=solve,
        default_puzzle="5x5",
        default_solver="V1",
        matrix_solvers=[SolverVersion.V1],
    )
