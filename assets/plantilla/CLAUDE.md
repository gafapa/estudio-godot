# {{GAME_NAME}}

{{PITCH}}

TODO: Add concrete pillars and genre constraints from docs/VISION.md.

## Rules

- English for all documentation, code identifiers, comments, reports and commit messages. Player-facing text uses translation keys.
- Mode: **{{MODE}}**. Automatic: make reversible in-scope decisions and record them in docs/DIRECTOR.md. Gated: wait for the Director at creative and milestone decisions. Ask before spending, publishing or destroying user work unless already authorized; inspect remotes before pushing.
- The main session is the Producer and authors tickets itself with the role skills (`implementar`, `arte`, `diseno`, `contratos`). docs/AGENTES.md holds roles, risk, review and ticket rules; read it when planning or delegating. Subagents (reviewer, researcher, playtester, occasional parallel authors) get their ticket and profile; they do not need AGENTES.md.
- Review is always by a `revisor` subagent that never sees the author's reasoning; without one, state that review was not independent.
- Run Godot only through `tools/*.sh`. The wrappers run it headless and bounded under one machine lease (only `tools/test.sh` runs parallel shards inside it) and close it afterwards. Never leave an engine running or touch the user's editors.

## Code standards

Follow docs/guides/gdscript-patterns.md. Reuse before building: use Godot built-ins first, then maintained, permissively licensed addons, and hand-write general systems only when neither fits (criteria in the guide). Typed GDScript (untyped declarations and unsafe access are errors), rules separated from presentation where practical, state changed only through validated commands, seeded RNG per subsystem, injectable clock, schema-validated balance data, versioned saves with migrations. Development telemetry stays local and off in release. Contract changes go through the Architect with an ADR.

TODO: Specify genre exceptions, performance budgets and known traps.

## Commands

| Command | Use |
|---|---|
| `bash tools/dev_check.sh <test-path>` | While coding: lint of changed files, data, focused tests. Not a delivery gate. |
| `bash tools/gate.sh <SHA> <ID> [base] [--fresh]` | Delivery: zone check, then lint, data and tests in an isolated worktree. A check is reused when the files it reads, the tools and the relevant environment match a pass from the last 24 h, so docs-only commits and pushes of a gated SHA skip Godot. `--fresh` reruns everything. |
| `bash tools/integrate.sh <branch> <ID> [main] [--fresh]` | Fast-forward an approved branch; the gated SHA becomes main, so no extra CI run. |
| `bash tools/ci.sh [--quick] [--commit SHA] [--fresh]` | Local CI; full mode adds Windows/Linux exports and PC smoke (after M2-01). |
| `bash tools/test.sh [-v] [path]` | Nonempty GdUnit4 suite; reimports only when project files changed. A directory runs changed tests first (stopping on failure), then parallel shards (`GODOT_TEST_SHARDS`, default auto). Tests must be order-independent and write only to `user://`. Exit 75 (`TESTS_DEFERRED`) means it could not run (low memory, busy machine): rerun, never report it as a result. |
| `bash tools/lint.sh [--fix] [files...]` | gdformat and gdlint; skips files that already passed with the same bytes, tools and config (`LINT_CACHE_DIR=off` checks all). |
| `bash tools/validate_data.sh [files...]` | Data schemas and duplicate IDs. |
| `bash tools/screenshot.sh res://scene.tscn WxH\|all [--fixture f] [--frames N] [--out p]` | Real render at {{SHOT_RES}}; inspect the PNGs. |
| `bash tools/export.sh windows\|linux\|android [debug\|release]` | Local build, never published. |
| `bash tools/pc_smoke.sh [--no-export] [--linux]` / `bash tools/android_smoke.sh [...]` | Smoke an exported build; Android reuses an existing device and keeps app data. |
| `bash tools/dump_api.sh [--force]` | Installed engine API for uncertain signatures. |
| `bash tools/playtest.sh <persona> [minutes] [seed]` | Bot playtest; exists after M1-B. |

## Environment and Git

Godot {{GODOT_VERSION}}. Platforms: {{PLATFORMS}}. Device: {{DEVICE}}. Python 3.10+ with tools/requirements.txt; GdUnit4 vendored in addons/gdUnit4.

Branches `feat/<ID>-<slug>` or `fix/<ID>-<slug>`, rebased on main before the gate. Integrate one ticket at a time with tools/integrate.sh; main stays playable. No force push, committed secrets or automatic publication. Record pending engine, export and device checks instead of marking them passed.
