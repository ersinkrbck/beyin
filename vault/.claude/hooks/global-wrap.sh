#!/bin/bash
# Global hook sarmalayicisi (~/.claude/settings.json buradan cagirir).
# Amac: vault'un hook'larini HANGI projede olursak olalim vault'a baglamak.
#   - lib.sh vault yolunu CLAUDE_PROJECT_DIR'dan alir -> burada vault'a sabitlenir
#   - gercek proje BEYIN_SOURCE_PROJECT ile flush.py'ye gecer (daily basligina yazilir)
#   - beyin.env: ozet/derleme calistiricisi ve modeller
#   - taskset: beyin.env BEYIN_CPUSET doluysa CPU siniri (kabuk disindan baslayan oturumlar icin de)
# Kullanim: global-wrap.sh <hook-adi>   (session-start|prompt-counter|recall|panel-pre|panel-post|panel-kapat|session-end|pre-compact)
set -u
VAULT="${BEYIN_VAULT:-{{VAULT_PATH}}}"
HOOK="$VAULT/.claude/hooks/$1.sh"
[ -x "$HOOK" ] || exit 0
[ -n "${BEYIN_INVOKED_BY:-}" ] && exit 0   # yz / motor alt surecleri hook tetiklemesin

export BEYIN_SOURCE_PROJECT="${CLAUDE_PROJECT_DIR:-$PWD}"
export CLAUDE_PROJECT_DIR="$VAULT"
export BEYIN_HARNESS="${BEYIN_HARNESS:-claude}"

if [ -f "$VAULT/.claude/beyin.env" ]; then
  set -a; . "$VAULT/.claude/beyin.env"; set +a
fi
export PYTHONDONTWRITEBYTECODE=1

CPUSET="${BEYIN_CPUSET:-}"
if [ -n "$CPUSET" ] && command -v taskset >/dev/null 2>&1; then
  exec taskset -c "$CPUSET" "$HOOK"
fi
exec "$HOOK"
