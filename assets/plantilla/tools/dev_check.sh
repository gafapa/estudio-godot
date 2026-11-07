#!/usr/bin/env bash
# Focused development feedback; never replaces immutable delivery/integration CI.
set -eu
cd "$(dirname "${BASH_SOURCE[0]}")/.."
[ "$#" = 1 ] && [ -n "$1" ] || { echo 'Usage: dev_check.sh <test-file-or-directory>' >&2; exit 2; }
# Lint only GDScript changed since main (committed, staged, unstaged or untracked); the gate lints everything.
CHANGED=()
if BASE="$(git merge-base HEAD "${DEV_CHECK_BASE:-main}" 2>/dev/null)"; then
  while IFS= read -r FILE; do
    case "$FILE" in addons/*|tools/godot-api/*|tools/out/*) continue ;; esac
    [ -f "$FILE" ] && CHANGED+=("$FILE")
  done < <({ git diff --name-only --diff-filter=d "$BASE" -- '*.gd'; git ls-files --others --exclude-standard -- '*.gd'; } | sort -u)
  if [ "${#CHANGED[@]}" -gt 0 ]; then bash tools/lint.sh "${CHANGED[@]}"; else echo 'lint: no changed GDScript'; fi
else
  bash tools/lint.sh
fi
bash tools/validate_data.sh
bash tools/test.sh "$1"
echo 'DEV_CHECK_ONLY: focused checks passed; delivery requires gate.sh on the committed SHA'
