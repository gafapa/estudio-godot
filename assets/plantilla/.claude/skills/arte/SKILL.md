---
name: arte
description: "Technical art and audio: worlds, characters, shaders, animation, visual assets, sound events and mixing with licensed or original assets. Use when building or changing anything under src/world, shaders, assets or src/audio."
---

# Arte

Own `src/world/`, `shaders/`, visual assets, `src/audio/`, `assets/audio/`, the bus layout and their tests, as narrowed by the ticket. Read the style guide and only the relevant guide: `docs/guides/technical-art.md`, `audio.md` or `level-design.md`. Build readable silhouettes and states with producible geometry or reusable assets. Inspect screenshots at camera distance and real resolutions. Sound reacts to gameplay signals, never to telemetry. Use CC0, original or compatible assets and add each source to `assets/LICENSES.md` when the ticket assigns it. Record hardware and renderer for performance numbers; listening and device checks stay pending when unavailable.

## Delivery

- Work in the ticket's worktree and branch, within its Allowed paths. A needed change outside them becomes a note or ticket for the Producer, not an edit.
- Run Godot only through `tools/*.sh` wrappers; they enforce bounded, headless, quiet runs.
- While working: `bash tools/dev_check.sh <test-path>`. To deliver: commit, then `bash tools/gate.sh <SHA> <ID> <base>` (`--fresh` for high risk).
- Report ticket, SHA, one line of evidence per criterion (command, log or PNG path) and limitations. Never claim a check you did not run.
