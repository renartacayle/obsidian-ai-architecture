#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VAULT_DIR="${VAULT_DIR:-$(cd "$SCRIPT_DIR/.." && pwd)}"
LOG_FILE="$VAULT_DIR/sync.log"
TRANSCRIPTS_DIR="${CHAT_TRANSCRIPTS_DIR:-$HOME/.gemini/antigravity/brain}"

cd "$VAULT_DIR"

{
  echo "=== [$(date '+%Y-%m-%d %H:%M:%S')] Weekly vault maintenance START ==="
  if [ -d "$TRANSCRIPTS_DIR" ]; then
    python3 "$VAULT_DIR/_tools/sync_conversations.py"
  else
    echo "[SYNC] Skipped (CHAT_TRANSCRIPTS_DIR not found: $TRANSCRIPTS_DIR)"
  fi
  python3 "$VAULT_DIR/_tools/distill_queue.py" list
  python3 "$VAULT_DIR/_tools/validate_and_index.py" --rebuild
  python3 "$VAULT_DIR/_tools/validate_and_index.py"

  if [ -d "$VAULT_DIR/.git" ] && [ -n "$(git status --porcelain)" ]; then
    git add -A
    git commit -m "chore(auto): weekly vault sync and health check" --quiet
    echo "[GIT] Auto-committed updates: $(git rev-parse --short HEAD)"
  else
    echo "[GIT] No changes to commit."
  fi
  echo "=== [$(date '+%Y-%m-%d %H:%M:%S')] Weekly vault maintenance END (OK) ==="
} >> "$LOG_FILE" 2>&1
