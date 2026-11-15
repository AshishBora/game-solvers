"""Shared grid puzzle representations and printing helpers."""


def get_cell_id(i, j):
    """Return canonical variable ID for grid cell (i, j)."""
    return f"{i}-{j}"


class GridPuzzle:
    """Base class for n x n grid puzzles."""

    def __init__(self, A):
        self.A = A
        self.n = len(A)

    def to_cell_str(self, value):
        return str(value)

    def pretty_print(self, sep=""):
        for i in range(self.n):
            row = [self.to_cell_str(self.A[i][j]) for j in range(self.n)]
            print(sep.join(row))


def print_banner(title):
    """Print a standardized section banner."""
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)
