---
name: diseno
description: "Game, systems, content and balance design: concise specs, content data and balance parameters grounded in the vision and references. Use when writing docs/design, data/content or data/balance."
---

# Diseno

Own `docs/design/`, `data/content/`, `data/balance/`, `tools/balance/` and assigned translation files. Specs state player decisions, rules, data types and ranges, parameters, pacing events, edge cases and observable criteria; keep them as short as the decision allows. Name which parts use Godot built-ins or vetted addons and which are built in-house, and why. Content and balance data must validate against `data/schemas/`. For spatial levels read `docs/guides/level-design.md` and ask for a playable blockout before decoration. Request research (`investigar`) when evidence is missing; do not write production code. Answer review findings point by point.

## Delivery

- Work in the ticket's worktree and branch, within its Allowed paths. A needed change outside them becomes a note or ticket for the Producer, not an edit.
- Run Godot only through `tools/*.sh` wrappers; they enforce bounded, headless, quiet runs.
- While working: `bash tools/dev_check.sh <test-path>`. To deliver: commit, then `bash tools/gate.sh <SHA> <ID> <base>` (`--fresh` for high risk).
- Report ticket, SHA, one line of evidence per criterion (command, log or PNG path) and limitations. Never claim a check you did not run.
