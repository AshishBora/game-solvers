from enum import Enum
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from constraint import *
from ortools.sat.python import cp_model

from common.cpsat import create_int_grid_vars, solve_cp_model
from common.grid import GridPuzzle, get_cell_id, print_banner


class PuzzleVersion(Enum):
    STANDARD = 1
    KILLER = 2


class SolverVersion(Enum):
    V1 = 1
    V2 = 2


class SudokuPuzzle(GridPuzzle):
    def to_cell_str(self, value):
        return str(value) if value else "."

    def pretty_print(self, sep=" "):
        super().pretty_print(sep=sep)


class KillerSudokuPuzzle(SudokuPuzzle):
    def __init__(self, A, cages):
        super().__init__(A)
        self.cages = cages

    def get_cage_sum(self, i, j, debug):
        for cage in self.cages:
            if (i, j) in cage[1]:
                return cage[0]
        if debug:
            return "."
        else:
            raise ValueError("No cage found for cell ({}, {})".format(i, j))

    def pretty_print(self, debug=False):
        for i in range(9):
            for j in range(9):
                print('{:<4}'.format(self.get_cage_sum(i, j, debug)), end=" ")
            print()



def get_puzzle():
    A = [[5, 3, 0, 0, 7, 0, 0, 0, 0],
         [6, 0, 0, 1, 9, 5, 0, 0, 0],
         [0, 9, 8, 0, 0, 0, 0, 6, 0],
         [8, 0, 0, 0, 6, 0, 0, 0, 3],
         [4, 0, 0, 8, 0, 3, 0, 0, 1],
         [7, 0, 0, 0, 2, 0, 0, 0, 6],
         [0, 6, 0, 0, 0, 0, 2, 8, 0],
         [0, 0, 0, 4, 1, 9, 0, 0, 5],
         [0, 0, 0, 0, 8, 0, 0, 7, 9]]

    B = [[0, 0, 7, 4, 0, 0, 0, 0, 0],
         [1, 0, 0, 0, 0, 0, 0, 0, 7],
         [0, 0, 0, 9, 0, 0, 0, 8, 0],
         [0, 0, 0, 0, 0, 0, 0, 9, 8],
         [0, 4, 0, 0, 6, 5, 0, 3, 0],
         [3, 0, 8, 0, 2, 0, 0, 0, 0],
         [4, 0, 0, 0, 0, 0, 0, 0, 0],
         [2, 0, 0, 5, 0, 0, 3, 0, 0],
         [0, 0, 1, 7, 0, 3, 0, 5, 0]]

    puzzle = SudokuPuzzle(B)
    return puzzle




def get_killer_sudoku_puzzle():
    A = [[0 for _ in range(9)] for _ in range(9)]
    cages = [
        # col1
        (25, [(0, 0), (1, 0), (2, 0), (2, 1)]),
        (12, [(3, 0), (3, 1), (4, 1)]),
        (15, [(4, 0), (5, 0), (6, 0)]),
        (21, [(8, 0), (8, 1), (8, 2)]),

        # col2
        (15, [(0, 1), (0, 2), (0, 3), (1, 1)]),
        (14, [(5, 1), (6, 1), (7, 1), (7, 0)]),

        # col3
        (16, [(1, 2), (1, 3), (2, 3)]),
        (14, [(2, 2), (3, 2)]),
        (14, [(4, 2), (4, 3)]),
        (8,  [(5, 2), (5, 3), (6, 2)]),
        (22, [(7, 2), (7, 3), (7, 4)]),

        # col4
        (17, [(3, 3), (3, 4), (3, 5)]),
        (15, [(6, 3), (6, 4)]),
        (15, [(8, 3), (8, 4), (8, 5), (8, 6)]),

        # col5
        (4,  [(0, 4)]),
        (6,  [(1, 4), (1, 5), (1, 6)]),
        (12, [(2, 4), (2, 5)]),
        (4,  [(4, 4), (5, 4)]),

        # col6
        (10, [(0, 5), (0, 6)]),
        (15, [(4, 5), (4, 6)]),
        (9,  [(5, 5), (6, 5)]),
        (12, [(7, 5), (7, 6)]),

        # col7
        (6,  [(2, 6), (3, 6)]),
        (18, [(5, 6), (6, 6), (6, 7)]),

        # col8
        (12, [(0, 7), (0, 8)]),
        (15, [(1, 7), (1, 8)]),
        (12, [(2, 7), (2, 8)]),
        (6, [(3, 7), (3, 8)]),
        (16, [(4, 7), (5, 7), (5, 8)]),
        (9, [(8, 7), (8, 8)]),

        # col9
        (3,  [(4, 8)]),
        (13, [(6, 8), (7, 8), (7, 7)]),
    ]

    # for cage in cages:
    #     puzzle = KillerSudokuPuzzle(A, [cage])
    #     puzzle.pretty_print(debug=True)
    #     print("===" * 80)

    puzzle = KillerSudokuPuzzle(A, cages)
    return puzzle


def get_puzzle_by_version(puzzle_version=PuzzleVersion.STANDARD):
    if puzzle_version == PuzzleVersion.KILLER:
        return get_killer_sudoku_puzzle()
    return get_puzzle()


def solve_cpsat(puzzle):
    """Solve a 9x9 Sudoku or Killer Sudoku puzzle using OR-Tools CP-SAT."""
    model = cp_model.CpModel()
    cell_vars = create_int_grid_vars(model, 9, 1, 9)

    # Given clues
    for i in range(9):
        for j in range(9):
            if puzzle.A[i][j]:
                model.add(cell_vars[get_cell_id(i, j)] == puzzle.A[i][j])

    # Row uniqueness
    for i in range(9):
        model.add_all_different([cell_vars[get_cell_id(i, j)] for j in range(9)])

    # Column uniqueness
    for j in range(9):
        model.add_all_different([cell_vars[get_cell_id(i, j)] for i in range(9)])

    # 3x3 box uniqueness
    for i in range(0, 9, 3):
        for j in range(0, 9, 3):
            model.add_all_different(
                [cell_vars[get_cell_id(x, y)] for x in range(i, i + 3) for y in range(j, j + 3)]
            )

    # Cage sum constraints for Killer Sudoku
    if isinstance(puzzle, KillerSudokuPuzzle):
        for cage_sum, cage_cells in puzzle.cages:
            model.add(sum(cell_vars[get_cell_id(i, j)] for i, j in cage_cells) == cage_sum)

    return solve_cp_model(model, cell_vars)


def solve(puzzle, solver_version=SolverVersion.V1, verbose=False):
    if verbose:
        puzzle.pretty_print()
        print("\nSolving...\n")

    if solver_version == SolverVersion.V2:
        solution = solve_cpsat(puzzle)
    else:
        problem = Problem()

        # Add variables for each cell
        for i in range(9):
            for j in range(9):
                problem.addVariable(get_cell_id(i, j), range(1, 10))

        # Add constraints that the given numbers cannot change
        for i in range(9):
            for j in range(9):
                if puzzle.A[i][j]:
                    problem.addConstraint(lambda x, val=puzzle.A[i][j]: x == val, [get_cell_id(i, j)])

        # Add row uniqueness constraints
        for i in range(9):
            problem.addConstraint(AllDifferentConstraint(), [get_cell_id(i, j) for j in range(9)])

        # Add column uniqueness constraints
        for j in range(9):
            problem.addConstraint(AllDifferentConstraint(), [get_cell_id(i, j) for i in range(9)])

        # Add 3x3 box uniqueness constraints
        for i in range(0, 9, 3):
            for j in range(0, 9, 3):
                box = [get_cell_id(x, y) for x in range(i, i+3) for y in range(j, j+3)]
                problem.addConstraint(AllDifferentConstraint(), box)

        # Cage constraints for killer sudoku
        if isinstance(puzzle, KillerSudokuPuzzle):
            for cage_sum, cage_cells in puzzle.cages:
                problem.addConstraint(ExactSumConstraint(cage_sum), [get_cell_id(i, j) for i, j in cage_cells])

        # Solve the problem
        solution = problem.getSolution()

    if verbose:
        if solution:
            for i in range(9):
                for j in range(9):
                    print(solution[get_cell_id(i, j)], end=" ")
                print()
        else:
            print("No solution found.")

    return solution


def main():
    print_banner("Attempting simple sudoku puzzle")
    puzzle = get_puzzle()
    solve(puzzle, SolverVersion.V2, verbose=True)

    print_banner("Attempting killer sudoku puzzle")
    puzzle = get_killer_sudoku_puzzle()
    solve(puzzle, SolverVersion.V2, verbose=True)


if __name__ == "__main__":
    main()
