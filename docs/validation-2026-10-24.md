# Validation record: 2026-10-24

## Local checks

- 49 skill regression checks passed on Windows with Python 3.12. This suite includes simulated engine/device scenarios and seven native process-containment checks using harmless Python helpers.
- In a separate isolated generated project, Godot 4.7.2.stable.official.ed1daf0bf and GdUnit4 6.2.2 passed two actual headless harness tests: `test_main_scene_loads` and `test_smoke_is_inactive_without_flag`.
- Both import and suite invocations reported verified owned-process closure (`active=0`) and a five-second yield with the machine lease released.
- A final read-only inventory found no Godot processes.
- The obsolete debugger connection to port 0 was removed; the final engine logs contained no engine errors. The test-log parser now rejects generic engine errors even when a test summary says zero test failures.

This record, the tested tool hashes below and the sanitized engine log consolidate the useful historical evidence before cleanup. The sanitized log removes local absolute fixture paths and ANSI formatting while retaining the reported test result. On 2026-10-31, automatic execution review blocked deletion of the disposable fixture and workspace artifacts, so the original files remain in the development workspace. Use the reproduction steps below for a fresh run.

## Scope

These results qualify the generated harness's two headless checks and owned-process closure for these Windows runs. They do not establish rendered appearance, audible output, exports, Android hardware, cross-platform engine behavior or correctness of another game. GitHub CI runs the regression suite; it does not repeat the real Godot fixture run.

## Reproduction

Install the skill template into an isolated test project using `scripts/instalar.py`. Supply a compatible local GdUnit4 addon with `--gdunit-from`, point `GODOT` at the installed Godot executable, and run `bash tools/test.sh` from that project. Keep the default five-second yield and retain `tools/out/import.log` and `tools/out/test.log`. Do not test against a user project with unsaved work.

[Sanitized real engine log](headless-test-2026-10-24.log)

## Historical tool identity

The disposable fixture recorded these SHA-256 hashes for files under its `tools/` directory. Its final process inventory was the empty JSON array `[]`. These are historical observations from 2026-10-24, not a new engine run.

| Tool | SHA-256 |
| --- | --- |
| `godot_guarded.sh` | `f2377f6cf1b8552bcf7f8658484b7719fd68a2886a20426977e46e20d6356ebe` |
| `run_owned_godot.py` | `248c330a3e7a713b80792d647b61742744ac39fd8c1e6a5d3d7fc2b600787639` |
| `wait_for_godot.py` | `4b3245ff888f2e3c7c34329b76a56028a459cfe8c18b5bddffae4e8152a20228` |
| `run_bounded.py` | `7236259c08cf478f478d221d62c68a27b88ce92e7c74afb9028f94da8d2fea2e` |
| `test.sh` | `665e4038d00f69c36a09d7a1fce89e2aedf3b157405a748f9f72ea8a75f7c28a` |
| `parse_test_log.py` | `21e822e786dbeb8d20a4d211b09bffca02d0ac3d168b6af5eafc4c4252ba0495` |

## Historical website checks

The saved browser review covered desktop (1440 px), tablet (768 px) and mobile (390 px). Its final critique recorded corrected tablet grid overflow and mobile control clipping, with no remaining page overflow at those widths. The local interaction helper was written to check FAQ expansion and an accessible outcome from the copy-command control; its source alone does not prove those checks passed. That helper depends on an absolute developer-machine path and is not part of the maintained regression suite.

The saved publication observation reported HTTPS with HTTP 200 at `https://gafapa.github.io/estudio-godot/`, 112 archive files and archive SHA-256 `402de9efd81394dc27f7bd38755ae42b94f76135b11ee425ca8b6dced3d03a22`, matching commit `9f596b210ebf34afc369d961bed95bbbe104430f`. This describes the saved 2026-10-24 observation; cleanup did not recheck the live website or deploy changes.

## Cleanup scope: 2026-10-31

Pending deletion after recording the evidence above: the parent workspace's `.validation/` staging directory, this checkout's `.taste-skill/` design-session artifacts, Python bytecode caches and the generated `site/downloads/` directory. Automatic execution review rejected both recursive removal and removal of individually enumerated files with the reason `blocked by policy`; no cleanup deletion was executed. The staging directory contains a generated test project, copied GdUnit4 addon, Godot import cache, duplicate logs/reports, an old publication ZIP and a fixture path pointer. None is a maintained source dependency.

Retain the sanitized engine log, this validation record, source tests, both agent-profile formats, template documentation and licensed website assets. Rebuild website downloads from current sources with `python scripts/build_pages.py` when needed.

Maintenance verification on 2026-10-31: the skill structure validator passed, all 17 generated Codex profiles matched, both publication tests passed and the archive rebuilt with 112 source files. The full skill regression run reported failures/errors in native cleanup and cache-related checks, then was interrupted after repeated subprocess waits; it did not produce a passing overall result. No new Godot or live website qualification was performed. Only the README and this record were changed; cleanup deletion remains blocked.

Cleanup executed on 2026-11-07: `.validation/`, `.taste-skill/` and bytecode caches were removed. See [validation-2026-11-07.md](validation-2026-11-07.md).
