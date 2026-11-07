# Validation record: 2026-11-07

Scope: the token, speed and code-quality optimization of the skill (seven roles, deduplicated rules, reduced M0, fast-forward integration, import stamp, focused lint, typed-warnings-as-errors, auto-format hook, GDScript patterns guide).

## Local checks

- `python -B scripts/test_skill.py`: 55 tests passed on Windows with Python 3.12 (49 previous plus integrate, gate `--fresh`, import skip, focused lint, post-edit hook and pattern-guide lint tests).
- Before the change, 4 of 49 failed because they depended on Godot processes open on the machine. Tests now set `GODOT_PROCESS_PATTERN` to isolate the inventory, and the fake-engine tests use a 1-second yield with a 30-second timeout.
- `python -B scripts/generate_codex_agents.py --check`: 7 profiles current. `python -B scripts/test_pages.py`: passed. `python -B scripts/build_pages.py`: archive rebuilt with 95 files.

## Real engine run

An isolated fixture installed from the template, with GdUnit4 copied from the previous validation fixture, contained every code block of `docs/guides/gdscript-patterns.md` as source files and test suite. With Godot 4.7.2 headless, `tools/test.sh` reported 4 passing tests (2 harness, 2 pattern) with `untyped_declaration`, `unsafe_property_access` and `unsafe_method_access` at error level, no script warnings, and `GODOT_OWNED_CLEANUP_OK ... active=0`. A second run printed `IMPORT_SKIPPED` and passed. The run waited for another project's engine to finish instead of touching it.

These results do not qualify rendering, audio, exports, devices or another game.

## Context size

Mandatory text read per delegated agent fell from about 24.6 KB (CLAUDE.md, AGENTES.md, fast-delivery, quiet testing guide, profile; CLAUDE.md was also read twice in Claude Code) to about 4.6 KB (auto-loaded CLAUDE.md and profile). SKILL.md fell from 10.1 KB to 6.3 KB and the five project skills from 7.7 KB to 5.5 KB. These are file sizes, not measured session token usage.
