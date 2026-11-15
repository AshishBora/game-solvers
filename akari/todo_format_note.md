# TODO.md format: note for agents

Keep one `TODO.md` per session as the single place I check for status. Use chat only for short messages. Put findings, plans and results in separate docs, and link every one of them from the TODO.

## Header

- Title `TODO` (or `TODO — <project>`), then a one-line goal.
- Short legend for any emoji or priority codes you use (`P0` > `P1` > `P2` > `P3`).
- Grouped links to the main docs (plans, results, designs). Link text is just the label.

## Sections, always in this order

1. **🙋 Needs your input**: everything waiting on me right now, and nothing else. Add a `_Last updated <time>_` line. Columns: `# | Category | What | Where | What I need from you`. Use one row per decision. In the last cell, list each option as a `• ` bullet on its own line and mark the recommended one. Any question you ask me in chat also gets a row here in the same turn. If nothing is waiting, keep one row: "Nothing needs your attention right now".
2. **⏳ In progress (no input needed yet)**: only work that is running right now. Add a `_Last updated_` line. Columns: `# | ETA | Category | What | Owner | Last verified | Next point where I'll need you`. Sort by ETA, soonest first. If an ETA slips, set a new one and note the slip in What. Give every running subagent its own row, with Owner linking to it by role name.
3. **🚧 Approved but blocked**: `# | ETA | Category | Priority | Task | Expected impact | Blocked on`, in priority order. When an item unblocks, start it and move it to ⏳.
4. **⛔ Blocked (not approved yet)**: same columns minus ETA, in priority order.
5. **📋 Open backlog (not approved yet)**: `# | Category | Priority | Task | Expected impact | Owner / notes`, in priority order, no duplicates.
6. **🧊 Parked (not planned soon)**: same columns as the backlog.
7. **📚 Artifact index**: every doc in the session, with its type.
8. **Done**: `# | Task | Evidence`. Every row links proof (a result, a change, a doc).
9. **Decisions log**: `Date | Time | Decision`. Merge rows on the same topic and drop ones that were later replaced.

## Rules

- No Status column. The section an item sits in is its status.
- Use short, stable row IDs in capitals (e.g. `CACHE-V2`) and keep them the same when a row moves between sections.
- Keep each cell to one short phrase. Details, paths and history go in the linked docs.
- An item lives in exactly one section. Move finished items to Done right away. Work that finished while I was away goes to 🙋 for my review first, not straight to Done.
- Update the TODO in the same turn as every delegation, result, check or decision I make. Keep ⏳ matching what is actually running.
- Write times in my local timezone.
- After a big cleanup (moving, merging or renaming docs), check that every link in the TODO still works and that each link's text matches its target.
