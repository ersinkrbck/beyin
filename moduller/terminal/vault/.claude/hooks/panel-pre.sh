#!/bin/bash
[ -n "${BEYIN_INVOKED_BY:-}" ] && exit 0
# PreToolUse (Edit|Write|Bash): dosyanın düzenleme öncesi kopyasını al; panel-post.sh diff için kullanır.
# Bash'te komutta geçen var olan dosyalar (≤8, ≤2 MB) $STATE/before.d/<sha> altına kopyalanır.
# Fail-open: python3/dosya yoksa sessiz çıkar. Terminal düzeni: 🛠️ 600-Arsenal/terminal.md
set -u
STATE_DIR="${XDG_RUNTIME_DIR:-/tmp}/beyin-panel/${ZELLIJ_SESSION_NAME:-default}"
mkdir -p "$STATE_DIR/before.d" 2>/dev/null || exit 0
HOOK_DIR=$(CDPATH= cd "$(dirname "$0")" 2>/dev/null && pwd)

IFS=$'\t' read -r ARAC DOSYALAR _ < <(python3 "$HOOK_DIR/_panel_yol.py" 2>/dev/null)
[ -n "${DOSYALAR:-}" ] || exit 0

rm -f "$STATE_DIR"/before.d/* 2>/dev/null
IFS='|' read -ra LISTE <<< "$DOSYALAR"
for f in "${LISTE[@]}"; do
  h=$(printf '%s' "$f" | sha1sum | cut -c1-16)
  if [ -f "$f" ]; then cp -f "$f" "$STATE_DIR/before.d/$h" 2>/dev/null || :; else : > "$STATE_DIR/before.d/$h"; fi
  printf '%s\n' "$f" > "$STATE_DIR/before.d/$h.path"
done
exit 0
