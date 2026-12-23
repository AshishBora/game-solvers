"""Heyawake puzzle solver using OR-Tools CP-SAT."""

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


def decode_rooms(task, width, height):
    """Decode `task` (`clue,w,h;` entries, `b` = no clue) into `[(clue, r0, c0, h, w)]`.

    Rooms are packed by repeatedly placing the next rectangle at the first empty cell in
    row-major order.
    """
    owner = [[-1] * width for _ in range(height)]
    rooms = []
    for entry in task.strip().strip(";").split(";"):
        clue_s, w_s, h_s = entry.split(",")
        clue = -1 if clue_s == "b" else int(clue_s)
        rw, rh = int(w_s), int(h_s)
        start = next(
            ((r, c) for r in range(height) for c in range(width) if owner[r][c] == -1),
            None,
        )
        if start is None:
            raise ValueError("More rooms than free cells")
        r0, c0 = start
        for r in range(r0, r0 + rh):
            for c in range(c0, c0 + rw):
                if r >= height or c >= width or owner[r][c] != -1:
                    raise ValueError(f"Room {entry!r} does not fit at {start}")
                owner[r][c] = len(rooms)
        rooms.append((clue, r0, c0, rh, rw))
    if any(owner[r][c] == -1 for r in range(height) for c in range(width)):
        raise ValueError("Rooms do not cover the whole grid")
    return rooms


class HeyawakePuzzle:
    """Heyawake puzzle on an `H x W` grid partitioned into rectangular rooms."""

    def __init__(self, rooms, width, height):
        self.rooms = rooms
        self.width = width
        self.height = height
        self.room_of = [[-1] * width for _ in range(height)]
        for idx, (_, r0, c0, rh, rw) in enumerate(rooms):
            for r in range(r0, r0 + rh):
                for c in range(c0, c0 + rw):
                    self.room_of[r][c] = idx

    @classmethod
    def from_task(cls, task, width, height):
        return cls(decode_rooms(task, width, height), width, height)

    def pretty_print(self):
        for row in self.room_of:
            print(" ".join(f"{v:>2}" for v in row))


def get_puzzle(puzzle_version):
    if puzzle_version == PuzzleVersion.SIX_BY_SIX:
        return HeyawakePuzzle.from_task(
            "b,1,2;1,1,2;1,1,1;b,2,1;1,1,1;b,4,1;2,2,4;0,1,1;b,3,1;1,2,3;b,2,1;b,2,2",
            width=6,
            height=6,
        )
    raise ValueError(f"Unsupported puzzle version: {puzzle_version}")


def _line_runs(room_ids):
    """Compress a line of room ids into `[(room_id, first_index, last_index)]` runs."""
    runs = []
    for i, rid in enumerate(room_ids):
        if runs and runs[-1][0] == rid:
            runs[-1][2] = i
        else:
            runs.append([rid, i, i])
    return runs


def solve_cpsat(puzzle):
    """Solve Heyawake using OR-Tools CP-SAT. Returns `{cid: 0|1}` (1=black)."""
    H, W = puzzle.height, puzzle.width
    N = H * W
    model = cp_model.CpModel()
    x = {
        get_cell_id(r, c): model.new_bool_var(get_cell_id(r, c))
        for r in range(H)
        for c in range(W)
    }

    # 1. Room clues
    for clue, r0, c0, rh, rw in puzzle.rooms:
        if clue >= 0:
            model.add(
                sum(x[get_cell_id(r, c)] for r in range(r0, r0 + rh) for c in range(c0, c0 + rw))
                == clue
            )

    # 2. No two orthogonally adjacent black cells
    for r in range(H):
        for c in range(W):
            if c + 1 < W:
                model.add(x[get_cell_id(r, c)] + x[get_cell_id(r, c + 1)] <= 1)
            if r + 1 < H:
                model.add(x[get_cell_id(r, c)] + x[get_cell_id(r + 1, c)] <= 1)

    # 3. A straight line of white cells may not cross two room borders (i.e. span three rooms)
    for r in range(H):
        runs = _line_runs(puzzle.room_of[r])
        for a, _, c in zip(runs, runs[1:], runs[2:]):
            model.add(sum(x[get_cell_id(r, cc)] for cc in range(a[2], c[1] + 1)) >= 1)
    for c in range(W):
        runs = _line_runs([puzzle.room_of[r][c] for r in range(H)])
        for a, _, b in zip(runs, runs[1:], runs[2:]):
            model.add(sum(x[get_cell_id(rr, c)] for rr in range(a[2], b[1] + 1)) >= 1)

    # 4. All white cells are connected (levels strictly decrease towards a single white root)
    is_root = {
        (r, c): model.new_bool_var(f"root_{r}_{c}") for r in range(H) for c in range(W)
    }
    model.add(sum(is_root.values()) == 1)
    level = {
        (r, c): model.new_int_var(0, N, f"lvl_{r}_{c}") for r in range(H) for c in range(W)
    }
    for r in range(H):
        for c in range(W):
            black = x[get_cell_id(r, c)]
            model.add_implication(is_root[(r, c)], black.negated())
            model.add(level[(r, c)] == 0).only_enforce_if(is_root[(r, c)])
            closers = []
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if not (0 <= nr < H and 0 <= nc < W):
                    continue
                cl = model.new_bool_var(f"cl_{r}_{c}_{nr}_{nc}")
                model.add_implication(cl, x[get_cell_id(nr, nc)].negated())
                model.add(level[(nr, nc)] + 1 <= level[(r, c)]).only_enforce_if(cl)
                closers.append(cl)
            # white and not root => has a white neighbour closer to the root
            model.add(sum(closers) >= 1).only_enforce_if([black.negated(), is_root[(r, c)].negated()])

    return solve_cp_model(model, x)


def solve(puzzle, solver_version=SolverVersion.V1):
    if solver_version == SolverVersion.V1:
        return solve_cpsat(puzzle)
    raise ValueError(f"Unsupported solver version: {solver_version}")


def main():
    puzzle = get_puzzle(PuzzleVersion.SIX_BY_SIX)
    print_banner("Attempting to solve 6x6 Heyawake")
    puzzle.pretty_print()
    sol = solve(puzzle, SolverVersion.V1)
    print_banner("Solution found")
    if sol is not None:
        for r in range(puzzle.height):
            print(" ".join("#" if sol[get_cell_id(r, c)] == 1 else "." for c in range(puzzle.width)))


if __name__ == "__main__":
    main()
