# Browser Subagent Playbook: `puzzle-nonograms.com`

Reference guide for reading and solving live Nonogram boards on `https://www.puzzle-nonograms.com/` using a browser subagent and `nonograms/solve_board.py` (`SolverVersion.V2` CP-SAT `add_automaton`).

## 1. Key Pitfall to Avoid

**Do not ask the browser subagent to read `var task` or hidden `<input>` values.**
The browser sandbox redacts `<input type="hidden">` values as `[REDACTED]` and strips `<script>` tags from untrusted page content. Always instruct it to read the **rendered clue DOM** instead.

## 2. DOM Selectors (`puzzle-nonograms.com`)

- **Grid cells:** `page.locator('.nonograms-cell-back .row').nth(row).locator('.cell').nth(col)`
  - Left-clicking once fills the cell black.
- **Submit button ("Done"):** `page.locator('#btnReady')` (or `page.getByRole('button', { name: 'Done' })`)

## 3. 3-Step Workflow

1. **Extract clues (`browser` subagent):**
   - Navigate to `https://www.puzzle-nonograms.com/` (or `?size=<id>`, e.g. `?size=2` for 15×15).
   - Dismiss any cookie/consent banner if present.
   - Read the rendered column clues (left-to-right) and row clues (top-to-bottom) as JSON `{"col_clues": [...], "row_clues": [...]}`.
2. **Solve locally:**
   ```bash
   python nonograms/solve_board.py --clues '{"row_clues": [...], "col_clues": [...]}'
   ```
3. **Fill & submit (`browser` subagent):**
   - Click each `[row, col]` cell once via `.nonograms-cell-back .row` → `.cell`.
   - Click `page.locator('#btnReady')` and verify the `"Congratulations! You have solved the puzzle..."` banner.
