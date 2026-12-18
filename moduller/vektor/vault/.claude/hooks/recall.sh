#!/bin/bash
[ -n "${BEYIN_INVOKED_BY:-}" ] && exit 0
# Prompt anında yerel vektör deposundan ilgili kayıtları çek ve bağlama enjekte et (bize özgü).
# Açık olması için beyin.env'de BEYIN_RECALL=1 ve Ollama servisi (systemd --user ollama) gerekir.
# Fail-open: venv/Ollama/depo yoksa ya da 4 s içinde cevap gelmezse sessizce çıkar. Ağa çıkmaz.

BEYIN_HOOK_DIR=$(CDPATH= cd "$(dirname "$0")" 2>/dev/null && pwd)
. "$BEYIN_HOOK_DIR/lib.sh" 2>/dev/null || exit 0

case "${BEYIN_RECALL:-}" in 1|true|yes) ;; *) exit 0 ;; esac

BEYIN_PY="$BEYIN_PROJECT_DIR/.venv-mem0/bin/python"
[ -x "$BEYIN_PY" ] || exit 0

# timeout GNU coreutils; macOS'ta yoksa gtimeout, o da yoksa süre sınırsız (beyin_ara kendi içinde hızlı döner).
BEYIN_TO=$(command -v timeout || command -v gtimeout || :)
BEYIN_OUT=$(${BEYIN_TO:+"$BEYIN_TO" 4} "$BEYIN_PY" "$BEYIN_PROJECT_DIR/.claude/scripts/beyin_ara.py" --hook 2>/dev/null || :)
[ -n "$BEYIN_OUT" ] || exit 0

beyin_emit UserPromptSubmit "$BEYIN_OUT"
exit 0
