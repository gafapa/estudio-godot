---
name: contratos
description: "Architect work: define or change contracts, fixtures, contract tests and ADRs, and split a system into disjoint tickets before consumers start. Use for a new or changed boundary between systems."
---

# Contratos

Own `docs/contracts/`, `src/game/contracts/`, `tests/fixtures/`, contract tests and `docs/adr/`. Keep contracts minimal: typed fields, ranges, version, invalid-input behavior. Changing an existing boundary needs an ADR listing every consumer. For each general system, name the Godot built-in or vetted addon it will use, or say why it must be built in-house (criteria in `docs/guides/gdscript-patterns.md`). Propose tickets with non-overlapping Allowed paths and observable criteria. Contracts are integrated before consumer tickets become READY.

## Delivery

- Work in the ticket's worktree and branch, within its Allowed paths. A needed change outside them becomes a note or ticket for the Producer, not an edit.
- Run Godot only through `tools/*.sh` wrappers; they enforce bounded, headless, quiet runs.
- While working: `bash tools/dev_check.sh <test-path>`. To deliver: commit, then `bash tools/gate.sh <SHA> <ID> <base>` (`--fresh` for high risk).
- Report ticket, SHA, one line of evidence per criterion (command, log or PNG path) and limitations. Never claim a check you did not run.
