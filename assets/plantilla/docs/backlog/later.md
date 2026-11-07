# Deferred foundation tickets

Promote each ticket to its milestone backlog when that milestone starts, and set its status to READY once dependencies are integrated.

### M1-A - Telemetry boundary and fixtures
- **Role:** arquitecto
- **Milestone:** M1 (when pacing must be measured)
- **Risk:** medium
- **Depends on:** M0-01
- **Origin:** template
- **Status:** BLOCKED
- **Objective:** Define the local development event contract.
- **Context:** docs/contracts/README.md.
- **Allowed paths:** `docs/contracts/telemetry.md`, `src/game/contracts/telemetry_event.gd`, `tests/fixtures/telemetry/**`, `tests/unit/game/contracts/**`
- **Acceptance criteria:**
  - [ ] Event and time types, ranges, version and local-only release policy are explicit.
  - [ ] Deterministic fixtures and contract tests cover normal, empty and invalid data.
- **Out of scope:** Telemetry implementation and gameplay rules.

### M1-B - Telemetry, minimal bot and playtest command
- **Role:** ingeniero
- **Milestone:** M1
- **Risk:** medium
- **Depends on:** M1-A
- **Origin:** template
- **Status:** BLOCKED
- **Objective:** Record telemetry (disabled in release); a seeded persona bot sends commands with fake time and records telemetry and captures.
- **Context:** Integrated M0-01 APIs and the M1-A contract.
- **Allowed paths:** `src/game/telemetry/**`, `src/game/bot/**`, `tools/playtest.sh`, `data/playtest/**`, `data/schemas/personas.schema.json`, `tests/unit/game/telemetry/**`, `tests/integration/bot/**`
- **Acceptance criteria:**
  - [ ] `bash tools/playtest.sh <persona> 1 42` succeeds and records telemetry; release builds record nothing.
  - [ ] The same seed produces the same event sequence; persona data validates against its schema.
- **Out of scope:** Real strategies for the final game.

### M2-01 - Export presets and PC smoke
- **Role:** ingeniero
- **Milestone:** M2 (earlier if the Director wants shareable builds)
- **Risk:** low
- **Depends on:** none
- **Origin:** template
- **Status:** BLOCKED
- **Objective:** Export supported desktop builds and smoke them.
- **Context:** CLAUDE.md commands and installed export templates.
- **Allowed paths:** `export_presets.cfg`
- **Acceptance criteria:**
  - [ ] Presets Windows Desktop and Linux, plus Android if targeted ({{PLATFORMS}}, package {{PACKAGE}}).
  - [ ] Exports print EXPORT_OK and PC smoke prints PC_SMOKE_OK; full CI passes. Missing templates or devices are recorded as pending.
- **Out of scope:** Signing, publication and downloads without authorization.
