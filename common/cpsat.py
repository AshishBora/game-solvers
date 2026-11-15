"""Shared OR-Tools CP-SAT model and solution helpers."""

from ortools.sat.python import cp_model

from common.grid import get_cell_id


def create_bool_grid_vars(model, n, predicate=None):
    """Create BoolVars keyed by `get_cell_id(i, j)` for cells matching `predicate(i, j)`."""
    cell_vars = {}
    for i in range(n):
        for j in range(n):
            if predicate is None or predicate(i, j):
                cid = get_cell_id(i, j)
                cell_vars[cid] = model.new_bool_var(cid)
    return cell_vars


def create_int_grid_vars(model, n, lb, ub):
    """Create IntVars in `[lb, ub]` keyed by `get_cell_id(i, j)` for an `n x n` grid."""
    cell_vars = {}
    for i in range(n):
        for j in range(n):
            cid = get_cell_id(i, j)
            cell_vars[cid] = model.new_int_var(lb, ub, cid)
    return cell_vars


def solve_cp_model(model, cell_vars):
    """Solve `model` and return `{cid: int_value}` dict, or `None` if infeasible."""
    solver = cp_model.CpSolver()
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    return {cid: int(solver.value(var)) for cid, var in cell_vars.items()}
