"""CLI benchmark runner for Thermometers puzzle solver."""

from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from common.benchmark import run_benchmark_cli
from thermometers.python_constraint_thermometers import (
    PuzzleVersion,
    SolverVersion,
    get_puzzle,
    solve,
)

PUZZLE_MAP = {"4x4": PuzzleVersion.FOUR_BY_FOUR}
SOLVER_MAP = {s.name: s for s in SolverVersion}

if __name__ == "__main__":
    run_benchmark_cli(
        description="Benchmark Thermometers puzzle solver.",
        puzzle_map=PUZZLE_MAP,
        solver_map=SOLVER_MAP,
        puzzle_loader=get_puzzle,
        solver_fn=solve,
        default_puzzle="4x4",
        default_solver="V1",
        matrix_solvers=[SolverVersion.V1],
    )
