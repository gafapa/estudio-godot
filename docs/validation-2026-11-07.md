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

Follow-up on 2026-11-08: the gate now caches lint, data and tests separately, keyed by the committed files each check reads plus tools and relevant environment. Documentation-only commits and pre-push runs of a gated SHA reuse earlier passes instead of rerunning Godot (confirmed by observing a real pre-push hook environment: Git adds `GIT_EXEC_PATH`, `GIT_PREFIX` and changes `PATH`, `TEMP` and `SHLVL`, which previously invalidated every receipt). The template also gained a reuse-before-building rule with addon selection criteria. Regression suite: 57/57 passing; Codex profiles current.

Follow-up on 2026-12-13: fixed a raw NUL byte in the patterns guide that made Git treat it as binary, isolated the regression suite's machine lease from real studio sessions, added a free-memory wait before engine launches (deferred runs exit 75 and are never cached or reported as results) and stopped `lint --fix` and the post-edit hook from rewriting files while an engine uses the checkout.

Follow-up on 2026-12-19: production metrics from two games showed gates at a median of 13 minutes (ajolote: 119 s lint of 535 files, about 100 s import, 581 s for 1888 tests in one engine) with no cache reuse, because every ticket changes code. Lint now remembers files that passed with the same bytes, tools and configuration: on ajolote's committed sources a full lint took 111 s, a repeat 2 s and a one-file change 4 s. Test directories now run the ticket's related tests first (stopping on failure) and then parallel shards under one machine lease, each with its own user data directory; `tools/test.sh` also raises the guard's 120 s per-engine limit to `TEST_TIMEOUT`. The shard path is covered by simulated-engine regression tests (65/65 passing); a real-engine timing on ajolote is pending because other sessions were using Godot at the time.

Follow-up on 2026-12-19 (roles): Anthropic's Claude Code documentation says a fresh subagent "first has to gather context your conversation already had, so it can end up slower", gives "parallelism or a fresh pair of eyes ... but not a smarter answer", and multi-agent systems use about 15× the tokens of chat. With gates serialized on one machine engine lease, three parallel authors mostly queued. The four authoring roles are now skills the Producer uses in its own context (`contratos`, `diseno`, `implementar`, `arte`); their subagents are thin and preload the same skill (`skills:`) for occasional parallel delegation, and Codex profiles inline it. Reviewer, researcher and playtester remain subagents. Default delegated WIP is 1.

Follow-up on 2026-12-20: added batch delivery for slow gates (authors lint, parse-check and commit; the Producer merges a batch into `integrate/BATCH-<id>`, checks seams, regenerates fixtures, runs one gate and integrates once) and four production traps to the patterns guide (worker-thread float divergence on Windows, committing `.uid` files, float ulp drift after JSON round trips, searching callers after moving functions). The quiet-testing guide now says not to restart a command the agent harness reaped for low memory. Regression suite: 67/67 passing; Codex profiles current; Pages build 101 files. No new real-engine run.
