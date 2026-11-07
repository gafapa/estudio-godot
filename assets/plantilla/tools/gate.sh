#!/usr/bin/env bash
# Ticket gate: validate committed changes in a unique detached worktree.
set -eu
cd "$(dirname "${BASH_SOURCE[0]}")/.."
USAGE='Usage: gate.sh <commit-or-branch> <ticket> [base] [--fresh]'
FRESH=(); POSITIONAL=()
for ARG in "$@"; do
  case "$ARG" in
    --fresh) FRESH=(--fresh) ;;
    -*) echo "$USAGE" >&2; exit 2 ;;
    *) POSITIONAL+=("$ARG") ;;
  esac
done
[ "${#POSITIONAL[@]}" -ge 2 ] && [ "${#POSITIONAL[@]}" -le 3 ] || { echo "$USAGE" >&2; exit 2; }
PY="${PYTHON:-python}"
command -v "$PY" >/dev/null 2>&1 || PY=python3
exec "$PY" tools/validate_commit.py --commit "${POSITIONAL[0]}" --ticket "${POSITIONAL[1]}" --base "${POSITIONAL[2]:-main}" --quick ${FRESH[@]+"${FRESH[@]}"}
