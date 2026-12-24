"""Tapa puzzle solver using OR-Tools CP-SAT."""

from enum import Enum
from pathlib import Path
import sys

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from ortools.sat.python import cp_model

from common.cpsat import solve_cp_model
from common.grid import get_cell_id, print_banner


class PuzzleVersion(Enum):
    SIX_BY_SIX = 1


class SolverVersion(Enum):
    V1 = 1  # OR-Tools CP-SAT


CYCLIC_8 = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]


def _cyclic_runs(bits):
    if not any(bits):
        return (0,)
    if all(bits):
        return (8,)
    start = next(i for i in range(8) if bits[i] == 1 and bits[(i - 1) % 8] == 0)
    runs = []
    cur = 0
    for k in range(8):
        if bits[(start + k) % 8]:
            cur += 1
        elif cur:
            runs.append(cur)
            cur = 0
    if cur:
        runs.append(cur)
    return tuple(sorted(runs))


def _build_tapa_patterns():
    patterns = {}
    for mask in range(256):
        bits = tuple((mask >> i) & 1 for i in range(8))
        patterns.setdefault(_cyclic_runs(bits), []).append(bits)
    return patterns


TAPA_PATTERNS = _build_tapa_patterns()


def _decode_tapa_task(task, width, height):
    cells = []
    i = 0
    while i < len(task):
        ch = task[i]
        if "a" <= ch <= "z":
            cells.extend([None] * (ord(ch) - ord("a") + 1))
            i += 1
        elif ch == "_":
            i += 1
        elif ch.isdigit():
            j = i
            while j < len(task) and task[j].isdigit():
                j += 1
            cells.append(tuple(sorted(int(d) for d in task[i:j])))
            i = j
        else:
            raise ValueError(f"Unknown task char: {ch!r}")
    if len(cells) != width * height:
        raise ValueError(f"Expected {width * height} cells, got {len(cells)}")
    return [cells[r * width : (r + 1) * width] for r in range(height)]


class TapaPuzzle:
    """Tapa puzzle: `clues[r][c]` is `None` or a sorted tuple of clue digits (0..8)."""

    def __init__(self, clues):
        self.clues = clues
        self.height = len(clues)
        self.width = len(clues[0]) if self.height else 0

    @classmethod
    def from_task(cls, task, width, height):
        return cls(_decode_tapa_task(task, width, height))

    def pretty_print(self):
        for row in self.clues:
            print(" ".join("." if v is None else "".join(map(str, v)) for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.SIX_BY_SIX:
        return TapaPuzzle.from_task("e3_12e3b7d33b2e12_0e", width=6, height=6)
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def solve_cpsat(puzzle):
    """Solve Tapa using OR-Tools CP-SAT. Returns `{cid: 0|1}` (1=black)."""
    H, W = puzzle.height, puzzle.width
    N = H * W
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }
    zero = model.new_constant(0)

    # 1. Clue cells are white and their 8 cyclic neighbors match their clue pattern
    for r in range(H):
        for c in range(W):
            clue = puzzle.clues[r][c]
            if clue is None:
                continue
            model.add(x[get_cell_id(r, c)] == 0)
            nbrs = [
                x[get_cell_id(r + dr, c + dc)]
                if 0 <= r + dr < H and 0 <= c + dc < W
                else zero
                for dr, dc in CYCLIC_8
            ]
            allowed = TAPA_PATTERNS.get(clue)
            if not allowed:
                return None
            model.add_allowed_assignments(nbrs, allowed)

    # 2. No 2x2 black block
    for r in range(H - 1):
        for c in range(W - 1):
            model.add(
                x[get_cell_id(r, c)]
                + x[get_cell_id(r + 1, c)]
                + x[get_cell_id(r, c + 1)]
                + x[get_cell_id(r + 1, c + 1)]
                <= 3
            )

    # 3. Single connected component of black cells (level-based reachability to a single black root)
    is_root = {(r, c): model.new_bool_var(f"root_{r}_{c}") for r in range(H) for c in range(W)}
    model.add(sum(is_root.values()) == 1)
    level = {(r, c): model.new_int_var(0, N, f"lvl_{r}_{c}") for r in range(H) for c in range(W)}
    for r in range(H):
        for c in range(W):
            blk = x[get_cell_id(r, c)]
            model.add_implication(is_root[(r, c)], blk)
            model.add(level[(r, c)] == 0).only_enforce_if(is_root[(r, c)])
            closers = []
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < H and 0 <= nc < W:
                    cl = model.new_bool_var(f"cl_{r}_{c}_{nr}_{nc}")
                    model.add_implication(cl, x[get_cell_id(nr, nc)])
                    model.add(level[(nr, nc)] + 1 <= level[(r, c)]).only_enforce_if(cl)
                    closers.append(cl)
            model.add(sum(closers) >= 1).only_enforce_if([blk, is_root[(r, c)].negated()])

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
    print_banner("Attempting to solve 6x6 Tapa")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join("#" if sol[get_cell_id(r, c)] == 1 else "." for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
