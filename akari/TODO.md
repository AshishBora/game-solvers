# TODO — Akari Solver Optimization

Speed up the Akari constraint solver in [Solver](python_constraint_akari.py) (from ~17.75s baseline on 10×10 toward millisecond-scale solving).

**Legend:** `P0` > `P1` > `P2` > `P3` | 🙋 Needs input | ⏳ Running | 🚧 Approved & blocked | ⛔ Blocked | 📋 Open backlog | 🧊 Parked

**Main docs:** [Solver](python_constraint_akari.py) · [Benchmark Script](benchmark.py) · [Regression Tests](test_akari.py) · [TODO Format](todo_format_note.md)

## 1. 🙋 Needs your input

_Last updated 2026-11-14 22:39_

| # | Category | What | Where | What I need from you |
| --- | --- | --- | --- | --- |
| `GITHUB-REPO` | GitHub | Create `AshishBora/game-solvers` repo & initial PR (`gh` not installed / no GitHub plugin) | [TODO](TODO.md) | • Install `gh` (`brew install gh`) and run `gh auth login` in your terminal (Recommended)<br>• Or create `AshishBora/game-solvers` on GitHub and share a token / push access |

## 2. ⏳ In progress (no input needed yet)

_Last updated 2026-11-14 22:39_

| # | ETA | Category | What | Owner | Last verified | Next point where I'll need you |
| --- | --- | --- | --- | --- | --- | --- |
| — | — | — | Nothing running right now | — | — | — |

## 3. 🚧 Approved but blocked

| # | ETA | Category | Priority | Task | Expected impact | Blocked on |
| --- | --- | --- | --- | --- | --- | --- |

## 4. ⛔ Blocked (not approved yet)

| # | Category | Priority | Task | Expected impact | Blocked on |
| --- | --- | --- | --- | --- | --- |

## 5. 📋 Open backlog (not approved yet)

| # | Category | Priority | Task | Expected impact | Owner / notes |
| --- | --- | --- | --- | --- | --- |

## 6. 🧊 Parked (not planned soon)

| # | Category | Priority | Task | Expected impact | Owner / notes |
| --- | --- | --- | --- | --- | --- |

## 7. 📚 Artifact index

| Doc | Type |
| --- | --- |
| [Solver](python_constraint_akari.py) | Akari constraint solver (`V1`–`V5`) |
| [Benchmark Script](benchmark.py) | CLI benchmark & spinner runner |
| [Regression Tests](test_akari.py) | 10×10 solution equivalence tests |
| [TODO Format](todo_format_note.md) | `TODO.md` format specification |

## 8. Done

| # | Task | Evidence |
| --- | --- | --- |
| `BENCH-V1` | Baseline 10×10 V1 benchmark (`N=5`): 17.75s avg | [Solver](python_constraint_akari.py) |
| `V3-DEDUP` | Deduplicate V1 binary no-clash constraints as `V3` (15.36s avg) | [`SolverVersion.V3`](python_constraint_akari.py#L24) · [Regression Tests](test_akari.py) |
| `V4-BUILTIN` | Replace `lambda` sums with `MaxSumConstraint(1)` & `ExactSumConstraint` as `V4` (6.22s avg) | [`SolverVersion.V4`](python_constraint_akari.py#L25) · [Regression Tests](test_akari.py) |
| `IMPORT-GUARD` | Remove Colab-only lines & guard top-level calls under `__main__` | [`__main__` guard](python_constraint_akari.py#L336-L338) |
| `REGRESS-10X10` | Add 10×10 regression test verifying `V3`, `V4`, and `V5` match `V1` (3/3 passed) | [Regression Tests](test_akari.py) |
| `CPSAT-BACKEND` | Implement & benchmark OR-Tools CP-SAT backend as `V5` (0.0053s avg on 10×10) | [`solve_cpsat`](python_constraint_akari.py#L180-L215) · [Regression Tests](test_akari.py) |
| `BENCH-EXTRACT` | Extract `benchmark_run` & `run_with_status_updates` into CLI `benchmark.py` | [Benchmark Script](benchmark.py) · [Solver](python_constraint_akari.py) |
| `BENCH-MATRIX` | Full `N=5` matrix (`7x7` & `10x10`): `V5` 0.0036s vs `V1` 17.80s (4924.93×) | [`benchmark_matrix`](benchmark.py#L38-L62) |

## 9. Decisions log

| Date | Time | Decision |
| --- | --- | --- |
| 2026-11-14 | 22:11 | Extract benchmarking code out of `python_constraint_akari.py` later (tracked in backlog) |
| 2026-11-14 | 22:20 | Use `MaxSumConstraint(1)` + `ExactSumConstraint` for `V4` (6.44s vs 7.39s for dedup binary) |
| 2026-11-14 | 22:24 | Guard top-level benchmark/status calls under `__main__` for testability |
| 2026-11-14 | 22:32 | Completed `CPSAT-BACKEND` with OR-Tools CP-SAT as `V5` (`0.0053s` avg on 10×10, verified against `V1`) |
| 2026-11-14 | 22:34 | Extracted benchmarking & spinner into `benchmark.py` (`--puzzle`, `--solver`, `--repeats`, `--spinner`) |
| 2026-11-14 | 22:36 | Dropped `ILLUM-CUSTOM` and `DOMAIN-PROP` from backlog (superseded by `V5` CP-SAT) |
