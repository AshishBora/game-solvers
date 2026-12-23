# game-solvers

OR-Tools CP-SAT and constraint solvers, scrapers, timing benchmarks, and live Playwright solve recordings for logic puzzles.

**YouTube Playlist:** [Logic Puzzle CP-SAT Solvers](https://www.youtube.com/playlist?list=PLY0weSq4o7dM)

## Solved Games

| Game | Folder | Source | Live Solve Recording |
|---|---|---|---|
| **Akari (Light Up)** | `akari/` | [puzzle-light-up.com](https://www.puzzle-light-up.com/) | [25×25 Hard (YouTube)](https://youtu.be/Qdh-Jw9yHCs) |
| **Battleships** | `battleships/` | [puzzle-battleships.com](https://www.puzzle-battleships.com/) | _Pending upload_ |
| **Binairo** | `binairo/` | [puzzle-binairo.com](https://www.puzzle-binairo.com/) | [20×20 Hard (YouTube)](https://youtu.be/gldEdM7V1qs) |
| **Binairo+** | `binairo_plus/` | [puzzle-binairo.com](https://www.puzzle-binairo.com/binairo-plus-6x6-easy/) | [20×20 Hard (YouTube)](https://youtu.be/l9mt5fc4M8k) |
| **Color Nonograms** | `color_nonograms/` | [nonograms.org/nonograms2](https://www.nonograms.org/nonograms2) | _Pending upload_ |
| **Galaxies** | `galaxies/` | [puzzle-galaxies.com](https://www.puzzle-galaxies.com/) | [30×30 Special Monthly (YouTube)](https://youtu.be/LXx69BCNelY) |
| **Heyawake** | `heyawake/` | [puzzle-heyawake.com](https://www.puzzle-heyawake.com/) | [35×35 Special Monthly (YouTube)](https://youtu.be/WSuMsrFG0pI) |
| **Hitori** | `hitori/` | [puzzle-hitori.com](https://www.puzzle-hitori.com/) | [35×35 Special Monthly (YouTube)](https://youtu.be/t8cajvZlQtU) |
| **Killer Sudoku** | `sudoku/` | [puzzle-killer-sudoku.com](https://www.puzzle-killer-sudoku.com/) | [Hard (YouTube)](https://youtu.be/x_20dpSbIPM) |
| **Kurodoko** | `kurodoko/` | [puzzle-kurodoko.com](https://www.puzzle-kurodoko.com/) | [20×20 (YouTube)](https://youtu.be/OrA0p_cZ78s) |
| **LITS** | `lits/` | [puzzle-lits.com](https://www.puzzle-lits.com/) | _Pending upload_ |
| **Lollipops** | `lollipops/` | [puzzle-lollipops.com](https://www.puzzle-lollipops.com/) | [25×25 Hard (YouTube)](https://youtu.be/szrEpKcZKuI) |
| **Masyu** | `masyu/` | [puzzle-masyu.com](https://www.puzzle-masyu.com/) | [25×25 Hard (YouTube)](https://youtu.be/z7hlyJIymt0) |
| **Minesweeper** | `minesweeper/` | [puzzle-minesweeper.com](https://www.puzzle-minesweeper.com/minesweeper-5x5-easy/) | _Pending upload_ |
| **Mosaic** | `mosaic/` | [puzzle-minesweeper.com](https://www.puzzle-minesweeper.com/mosaic-5x5-easy/) | _Pending upload_ |
| **Nonograms** | `nonograms/` | [puzzle-nonograms.com](https://www.puzzle-nonograms.com/) | _Pending upload_ |
| **Norinori** | `norinori/` | [puzzle-norinori.com](https://www.puzzle-norinori.com/) | _Pending upload_ |
| **Pipes** | `pipes/` | [puzzle-pipes.com](https://www.puzzle-pipes.com/) | _Pending upload_ |
| **Shakashaka** | `shakashaka/` | [puzzle-shakashaka.com](https://www.puzzle-shakashaka.com/) | _Pending upload_ |
| **Shingoki** | `shingoki/` | [puzzle-shingoki.com](https://www.puzzle-shingoki.com/) | _Pending upload_ |
| **Slant** | `slant/` | [puzzle-slant.com](https://www.puzzle-slant.com/) | _Pending upload_ |
| **Square Jam** | `square_jam/` | [puzzle-square-jam.com](https://www.puzzle-square-jam.com/) | _Pending upload_ |
| **Stitches** | `stitches/` | [puzzle-stitches.com](https://www.puzzle-stitches.com/) | _Pending upload_ |
| **Sudoku** | `sudoku/` | [puzzle-sudoku.com](https://www.puzzle-sudoku.com/) | _Pending upload_ |
| **Thermometers** | `thermometers/` | [puzzle-thermometers.com](https://www.puzzle-thermometers.com/) | _Pending upload_ |
| **Yin-Yang** | `yinyang/` | [puzzle-yin-yang.com](https://www.puzzle-yin-yang.com/) | _Pending upload_ |

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run unit tests for a game
python -m unittest hitori.test_hitori -v

# Run CLI benchmark
python -m hitori.benchmark

# Record a live solve video
python -m hitori.record_solve
```
