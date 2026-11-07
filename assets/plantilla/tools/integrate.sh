#!/usr/bin/env bash
# Fast-forward an approved branch so the integrated SHA is exactly the gated SHA.
set -eu
cd "$(dirname "${BASH_SOURCE[0]}")/.."
USAGE='Usage: integrate.sh <branch-or-commit> <ticket> [main] [--fresh]'
FRESH=(); POSITIONAL=()
for ARG in "$@"; do
  case "$ARG" in
    --fresh) FRESH=(--fresh) ;;
    -*) echo "$USAGE" >&2; exit 2 ;;
    *) POSITIONAL+=("$ARG") ;;
  esac
done
[ "${#POSITIONAL[@]}" -ge 2 ] && [ "${#POSITIONAL[@]}" -le 3 ] || { echo "$USAGE" >&2; exit 2; }
SOURCE="${POSITIONAL[0]}"; TICKET="${POSITIONAL[1]}"; MAIN="${POSITIONAL[2]:-main}"
SHA="$(git rev-parse --verify "${SOURCE}^{commit}")" || { echo "Unknown commit: $SOURCE" >&2; exit 2; }
[ "$(git branch --show-current)" = "$MAIN" ] || { echo "Check out $MAIN before integrating" >&2; exit 2; }
[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "$MAIN has uncommitted changes" >&2; exit 2; }
if ! git merge-base --is-ancestor HEAD "$SHA"; then
  echo "INTEGRATE_REJECTED: $SOURCE is not based on $MAIN. Rebase it, gate the new SHA and recheck affected review criteria." >&2
  exit 1
fi
# Reuses the delivery receipt for this SHA when valid; the zone check always reruns.
bash tools/gate.sh "$SHA" "$TICKET" "$MAIN" ${FRESH[@]+"${FRESH[@]}"}
git merge --ff-only --quiet "$SHA"
echo "INTEGRATED $TICKET $SHA"
