#!/usr/bin/env bash
# After a GDScript edit: apply gdformat in place, then block only on gdlint findings.
set -u
PY="${PYTHON:-python}"; command -v "$PY" >/dev/null 2>&1 || PY=python3
INPUT="$(cat)"
FILE="$(printf '%s' "$INPUT" | "$PY" -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))' 2>/dev/null | tr -d '\r')"
case "$FILE" in *.gd) ;; *) exit 0 ;; esac
case "$FILE" in */addons/*|*/godot-api/*|*/tools/out/*) exit 0 ;; esac
[ -f "$FILE" ] || exit 0
if ! "$PY" -m gdtoolkit.formatter --check "$FILE" >/dev/null 2>&1; then
  if "$PY" -m gdtoolkit.formatter "$FILE" >/dev/null 2>&1; then
    # Tell the agent the file changed on disk so its next edit starts from the formatted text.
    "$PY" -c 'import json,sys; print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "gdformat reformatted " + sys.argv[1] + "; re-read it before the next edit."}}))' "$FILE"
  else
    echo "gdformat could not parse $FILE; fix the syntax error." >&2
    exit 2
  fi
fi
if ! RESULT="$("$PY" -m gdtoolkit.linter "$FILE" 2>&1)"; then
  printf '%s\n' "$RESULT" >&2
  exit 2
fi
exit 0
