#!/usr/bin/env bash
# Run a nonempty GdUnit4 suite with mandatory bounded execution and strict log checks.
set -u
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 2
VERBOSE=0; TARGET=""
for ARG in "$@"; do
  case "$ARG" in
    -v) VERBOSE=1 ;;
    -h|--help) echo 'Usage: test.sh [-v] [test-file-or-directory]'; exit 0 ;;
    -*) echo "Unknown option: $ARG" >&2; exit 2 ;;
    *) [ -z "$TARGET" ] || { echo 'Only one test target is allowed' >&2; exit 2; }; TARGET="$ARG" ;;
  esac
done
TARGET="${TARGET:-tests}"; TARGET="${TARGET#res://}"; TARGET="${TARGET#./}"; TARGET="${TARGET%/}"
[ -e "$TARGET" ] || { echo "Missing test target: $TARGET" >&2; exit 2; }
if [ -d "$TARGET" ]; then
  FOUND="$(find "$TARGET" -type f \( -name 'test_*.gd' -o -name '*_test.gd' \) -print -quit)"
  [ -n "$FOUND" ] || { echo 'TESTS_FAILED: no tests found' >&2; exit 1; }
fi
[ -f addons/gdUnit4/bin/GdUnitCmdTool.gd ] || { echo 'Missing GdUnit4 runner' >&2; exit 2; }
PY="${PYTHON:-python}"; command -v "$PY" >/dev/null 2>&1 || PY=python3
GODOT_REAL="${GODOT:-godot}"; export GODOT_REAL
. tools/lib/godot_guard.sh
godot_guard_acquire || exit 2
trap godot_guard_release EXIT
mkdir -p tools/out; touch tools/out/.gdignore
LOG=tools/out/test.log
# A run that never started (busy machine, low memory, lock timeout) is deferred, not a result.
deferred() {
  local reason
  reason="$(grep -hoE 'GODOT_LOW_MEMORY[^;]*|GODOT_WAIT_TIMEOUT|LOCK_TIMEOUT[^(]*' "$1" 2>/dev/null | head -1)"
  [ -n "$reason" ] || return 1
  echo "TESTS_DEFERRED: $reason. Not a pass or a failure; rerun when the machine is free." >&2
  exit 75
}
# Reimport unless every imported file (paths, sizes, mtimes) matches the last successful import.
# Fresh worktrees used by the gate have no .godot directory, so they always import.
STAMP=tools/out/import.stamp
CURRENT="$("$PY" tools/import_stamp.py . 2>/dev/null)" || CURRENT=""
if [ -z "${GODOT_FORCE_IMPORT:-}" ] && [ -n "$CURRENT" ] && [ -d .godot ] && [ -f "$STAMP" ] && [ "$(cat "$STAMP")" = "$CURRENT" ]; then
  echo 'IMPORT_SKIPPED: project unchanged since the last successful import'
else
  rm -f "$STAMP"
  "$PY" tools/run_bounded.py "${TEST_TIMEOUT:-600}" tools/godot_guarded.sh --headless --path . --import > tools/out/import.log 2>&1
  RC=$?
  [ "$RC" -eq 0 ] || deferred tools/out/import.log
  if [ "$RC" -ne 0 ] || grep -qE 'SCRIPT ERROR|Parse Error|Failed to load script|^ERROR:' tools/out/import.log; then
    echo 'TESTS_FAILED: project import failed' >&2; tail -20 tools/out/import.log >&2; exit 2
  fi
  "$PY" tools/import_stamp.py . > "$STAMP" 2>/dev/null || rm -f "$STAMP"
fi
"$PY" tools/run_bounded.py "${TEST_TIMEOUT:-600}" tools/godot_guarded.sh --headless --path . -s -d res://addons/gdUnit4/bin/GdUnitCmdTool.gd -a "res://$TARGET" -c --ignoreHeadlessMode -rd res://tools/out/reports -rc 2 > "$LOG" 2>&1
RC=$?
[ "$VERBOSE" = 0 ] || cat "$LOG"
[ "$RC" -eq 0 ] || deferred "$LOG"
if "$PY" tools/parse_test_log.py "$LOG" "$RC"; then exit 0; fi
tail -30 "$LOG" >&2
exit 1
