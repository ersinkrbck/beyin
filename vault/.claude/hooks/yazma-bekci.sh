#!/bin/bash
# PreToolUse/Edit|Write|NotebookEdit: daily/ ve knowledge/ elle yazılmaz (exit 2). Ayrıntı: _yazma_bekci.py
[ -n "${BEYIN_INVOKED_BY:-}" ] && exit 0
command -v python3 >/dev/null 2>&1 || exit 0
exec python3 "$(dirname "$0")/_yazma_bekci.py"
