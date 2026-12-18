#!/bin/bash
[ -n "${BEYIN_INVOKED_BY:-}" ] && exit 0
# UserPromptSubmit / SessionEnd: açık diff pop-up'ını kapat (yeni prompt girilince ya da oturum bitince).
# Pop-up aksi hâlde yeni bir yazma olana kadar açık kalır. Terminal düzeni: 🛠️ 600-Arsenal/terminal.md
set -u
[ -n "${ZELLIJ_SESSION_NAME:-}" ] || exit 0
STATE_DIR="${XDG_RUNTIME_DIR:-/tmp}/beyin-panel/$ZELLIJ_SESSION_NAME"
[ -f "$STATE_DIR/popup.id" ] || exit 0
zellij action close-pane --pane-id "$(cat "$STATE_DIR/popup.id")" >/dev/null 2>&1 || :
rm -f "$STATE_DIR/popup.id"
exit 0
