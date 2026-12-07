#!/usr/bin/env bash
set -euo pipefail
SKILL_ROOT="${SKILL_ROOT:-$HOME/.cursor/skills/cscse-review}"
CASE="${1:-E01}"
GROUP="${2:-C}"
ROOT="${RUN_ROOT:-$HOME/cscse-v25-runs}"
STAMP=$(date +%Y%m%d-%H%M%S)
WS="$ROOT/${CASE}-${GROUP}-${STAMP}"
SRC="$SKILL_ROOT/docs/v2/evals/datasets/$CASE"
if [[ ! -d "$SRC/agent_input" ]]; then
  echo "missing $SRC/agent_input" >&2
  exit 1
fi
mkdir -p "$WS/input" "$WS/output" "$WS/notes"
cp -R "$SRC/agent_input/"* "$WS/input/"
if [[ -d "$SRC/sealed_reference" ]]; then
  cp -R "$SRC/sealed_reference" "$WS/notes/sealed_reference"
fi
[[ -f "$SRC/SCORE.md" ]] && cp "$SRC/SCORE.md" "$WS/notes/"
echo "Workspace: $WS"
echo "Open this folder in a NEW agent session. Do NOT copy sealed_reference into the model context."
