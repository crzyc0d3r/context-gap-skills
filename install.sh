#!/usr/bin/env bash
# Install both skills into the Claude Code user skills directory.
set -euo pipefail
cd "$(dirname "$0")"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
mkdir -p "$DEST"
cp -r skills/web-content-fetch skills/backend-snapshot "$DEST/"
echo "Installed web-content-fetch and backend-snapshot to $DEST"
