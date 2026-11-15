# Browser Subagent Playbook: `puzzle-light-up.com`

Reference guide for reading and solving live Akari boards on `https://www.puzzle-light-up.com/` using a browser subagent and `akari/solve_board.py` (`SolverVersion.V5` CP-SAT).

## 1. Key Pitfall to Avoid

**Do not ask the browser subagent to read `var task` or hidden `<input>` values.**
The browser sandbox redacts `<input type="hidden">` values as `[REDACTED]` and strips `<script>` tags from untrusted page content, causing the subagent to loop trying to extract `task`. Always instruct it to read the **rendered board DOM** instead.

## 2. DOM Selectors (`puzzle-light-up.com`)

- **Board cells:** `page.locator('.board-back > div')`
  - Index `0` is `.print-helper` (skip it).
  - Indices `1` through `n * n` are the cells in row-major order: `1 + row * n + col`.
  - Cell decoding from `class` + `innerText`:
    - `class` includes `wall` → `5` (unnumbered black cell)
    - `class` includes `light-up-task-cell` (without `wall`) → `parseInt(innerText.trim(), 10)` (`0`–`4`)
    - Otherwise (`cell selectable`) → `6` (white cell)
- **Submit button ("Done"):** `page.locator('#btnReady')` (or `page.getByRole('button', { name: 'Done' })`)

## 3. 3-Step Workflow

1. **Extract grid (`browser` subagent):**
   - Navigate to `https://www.puzzle-light-up.com/` (or `?size=<id>`).
   - Dismiss any cookie/consent banner if present.
   - Read `.board-back > div` (indices `1..n*n`) into an `n × n` JSON matrix and return it.
2. **Solve locally:**
   ```bash
   python akari/solve_board.py --grid '<2D JSON grid>'
   ```
3. **Fill & submit (`browser` subagent):**
   - Click each `[row, col]` cell once at `page.locator('.board-back > div').nth(1 + row * n + col)`.
   - Click `page.locator('#btnReady')` and verify the `"Congratulations! You have solved the puzzle..."` banner.
