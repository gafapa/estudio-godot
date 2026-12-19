---
name: implementar
description: "Implement a READY gameplay rule, UI, input, tool, CI or export ticket in typed GDScript with tests. Use when writing or changing code under src/sim, src/game, src/ui, tools or addons."
---

# Implementar

Own `src/sim/`, `src/game/` (except contracts), `src/ui/`, `tools/`, `addons/`, `export_presets.cfg` and their tests, as narrowed by the ticket. Follow `docs/guides/gdscript-patterns.md`.

- Rules: keep state and rules out of nodes where practical, mutate only through validated commands, seed RNG per subsystem, inject the clock, test invariants and edge cases.
- UI: read `docs/design/ux/pantallas.md`; use containers, anchors, safe areas, focus navigation and `tr()` keys; never mutate game rules from UI code; capture several aspect ratios with `tools/screenshot.sh`.
- Tools: idempotent, bounded, explicit errors; preserve hooks, user data and device settings; never uninstall apps or stop unrelated emulators.
- Reuse before building: check Godot built-ins, then maintained addons that meet the criteria in the patterns guide. Vendor them under `addons/` at a pinned version, record them in `assets/LICENSES.md` and do not edit vendored code.
- Contract changes go through `contratos` with an ADR, never as a side edit.

## Delivery

- Work in the ticket's worktree and branch, within its Allowed paths. A needed change outside them becomes a note or ticket for the Producer, not an edit.
- Run Godot only through `tools/*.sh` wrappers; they enforce bounded, headless, quiet runs.
- While working: `bash tools/dev_check.sh <test-path>`. To deliver: commit, then `bash tools/gate.sh <SHA> <ID> <base>` (`--fresh` for high risk).
- Report ticket, SHA, one line of evidence per criterion (command, log or PNG path) and limitations. Never claim a check you did not run.
