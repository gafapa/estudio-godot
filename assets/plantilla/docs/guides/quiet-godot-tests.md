# Quiet, cooperative Godot tests

Prefer headless tests for import, parsing, unit/integration rules, data and smoke checks. `tools/godot_guarded.sh` injects `--headless` by default, which uses headless display and dummy audio. Do not open the editor/project manager for automated tests. A headless pass does not qualify rendered appearance, audible quality or physical interaction.

## Share machine time

Run bounded engine sessions through the guard. It takes a machine lease shared by installed studios, checks for existing Godot processes, and waits up to `GODOT_IDLE_WAIT` (default 30 seconds) without touching them. If another engine remains active, return a pending/blocked test result instead of opening another instance. Noncooperating tools can still race a process inventory; the lease coordinates tools using the same path. `GODOT_PROCESS_PATTERN` overrides the process-name regex used for that inventory; only the skill's regression tests set it, so engines the user has open do not change their results.

After every engine invocation, including import, close the owned process tree, verify closure, release the machine lease and yield for five seconds before the next invocation. No machine lease or owned engine remains during this gap. `GODOT_YIELD_SECONDS` accepts 1–60 seconds; the default is 5 and zero is rejected. Keep normal suites small enough to return machine time regularly. `tools/test.sh` skips the import invocation when `tools/out/import.stamp` matches every imported file's path, size and modification time and `.godot/` exists; set `GODOT_FORCE_IMPORT=1` to force it. Isolated gate worktrees import whenever they run tests; the gate skips both when a passing test run with the same inputs is cached. `GODOT_RUN_TIMEOUT` defaults to 120 seconds and bounds each invocation; `tools/test.sh` raises it to `TEST_TIMEOUT` so a suite is never cut by the generic limit. Do not run continuous engine/retry loops.

## Parallel test shards

`tools/test.sh <directory>` holds the machine lease once for the whole run, waits for idleness and memory, then runs several headless engines at the same time under that lease. Tests related to the ticket's changed files (passed by the gate) run first in one engine; if they fail the run stops there, otherwise the remaining files are split across shards balanced by recorded durations (`TEST_TIMINGS_FILE`, shared by gate worktrees). The shard count `GODOT_TEST_SHARDS` defaults to `auto`: up to four, one per three CPU cores, limited by free memory above `GODOT_MIN_FREE_MB` at `GODOT_ENGINE_MB` (default 768) per engine. Set it to 1 on a tight machine. Each shard has its own user data directory (`tools/out/godot-home-<shard>`), report directory and log; `tools/out/test.log` combines them. Tests must therefore not depend on order or on another suite's state, and must write only to `user://` or unique temporary paths, never to fixed `res://` files. A single test file runs in one engine as before. `TEST_TIMEOUT` (default 600 s) bounds each engine.

The default shared lease is `godot-studio-machine-engine.lock` in the host temporary directory, independent of repository/worktree. Other cooperating applications can use the same path through `GODOT_MACHINE_LOCK`. Releasing a lease and yielding gives them an opportunity, not a guarantee of fair scheduling.

## Always close only owned processes

The guard launches through `tools/run_owned_godot.py`. On Windows a private kill-on-close Job Object contains the engine and descendants atomically; console subprocesses are hidden. The helper terminates residual owned descendants on normal exit, failure, cancellation or timeout and verifies the private job is empty before writing its closure receipt. On POSIX, a private process group is terminated and checked; cross-platform qualification must be reported separately.

The guard releases its lease only after a verified closure receipt. An unverified shutdown fails the run and quarantines the lease for inspection. Never remove a quarantine or kill an unrelated editor to force a retry. Preserve the user's existing editors and other applications; do not use global process-name termination.

## Memory pressure and interrupted runs

The guard checks free physical memory before each engine launch and waits up to `GODOT_IDLE_WAIT` for `GODOT_MIN_FREE_MB` (default 1024; 0 disables). If memory stays low it does not start the engine: `tools/test.sh` reports `TESTS_DEFERRED` and `ci.sh` reports `CI_LOCAL_DEFERRED`, both with exit code 75. A deferred check is neither a pass nor a failure and is never cached. Check memory yourself before starting several agents; on a tight machine run one engine at a time and keep other heavy sessions closed. A run killed by the host or agent harness (out of memory, usage limit, timeout) is not a result: record it as interrupted, close only its owned orphans, and relaunch once when memory allows or the user asks. Never report an interrupted run as passing or failing. If the agent harness itself stopped a background command for low memory, do not restart it on your own: report it and wait for the user (in Claude Code, `CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP=1` at startup turns that reaping off). Formatters must not rewrite files an engine is parsing. While an engine run holds a checkout, `tools/lint.sh --fix` exits 75 with `LINT_FIX_DEFERRED`, and the Claude post-edit hook skips formatting and says so; run `--fix` after the run.

## Tests requiring rendering

Only explicitly rendered checks set `GODOT_REQUIRE_RENDERING=1`. `tools/screenshot.sh` does this for its actual capture, uses dummy audio and positions the window offscreen; imports remain headless. Use a bounded capture and close it immediately. Do not silently substitute headless images for a real rendering check. Give captures enough frames for asynchronous loading and read the image: a loading screen or spinner is a failed capture, not evidence. Leave manual interaction/listening pending when it would interrupt the user and has not been requested.

Keep stdout/log evidence with engine version, test count and exit status. Confirm `GODOT_OWNED_CLEANUP_OK ... active=0` and `GODOT_YIELD` in engine logs; run a read-only process inventory after the batch to confirm no owned engine remains. Missing engine/addon or an active unrelated engine is a limitation, never a passed test.

Source: [Godot command-line reference](https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html).
