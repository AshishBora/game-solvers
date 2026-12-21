"""CLI benchmark runner for Color Nonogram puzzle solver."""

from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from color_nonograms.python_constraint_color_nonograms import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)
from common.benchmark import run_benchmark_cli

PUZZLE_MAP = {"5x5": PuzzleVersion.FIVE_BY_FIVE_COLOR}
SOLVER_MAP = {s.name: s for s in SolverVersion}

if __name__ == "__main__":
    run_benchmark_cli(
        description="Benchmark Color Nonogram puzzle solver.",
        puzzle_map=PUZZLE_MAP,
        solver_map=SOLVER_MAP,
        puzzle_loader=get_puzzle,
        solver_fn=solve,
        default_puzzle="5x5",
        default_solver="V1",
        matrix_solvers=[SolverVersion.V1],
    )
