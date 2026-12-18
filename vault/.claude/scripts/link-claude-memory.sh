#!/bin/bash
# Claude Code'un proje hafızalarını (~/.claude/projects/<proje>/memory/) vault'ta salt-okunur
# symlink olarak görünür kılar: <vault>/🔮 850-Companion/claude-memory/<ad> -> .../memory
# Obsidian symlink'i indeksler; Claude Code kendi dizinine yazmaya devam eder (rsync yok, kopya yok).
#
#   scripts/link-claude-memory.sh [VAULT]        (varsayılan ~/Beyin). Tekrar çalıştırmak güvenli.
set -u
VAULT="${1:-$HOME/Beyin}"
DST="$VAULT/🔮 850-Companion/claude-memory"
PROJ="$HOME/.claude/projects"
[ -d "$PROJ" ] || { echo "Claude Code proje dizini yok: $PROJ"; exit 0; }
mkdir -p "$DST"
HOMEKEY=$(printf '%s' "$HOME" | sed 's#/#-#g')     # /home/ayse -> -home-ayse
n=0
for m in "$PROJ"/*/memory; do
  [ -d "$m" ] || continue
  key=$(basename "$(dirname "$m")")                # -home-ayse-projem
  name="${key#$HOMEKEY}"; name="${name#-}"         # projem ; ev dizini için boş
  [ -n "$name" ] || name=global
  [ -e "$DST/$name" ] && continue
  ln -s "$m" "$DST/$name" && { echo "  $name -> $m"; n=$((n+1)); }
done
echo "yeni symlink: $n (dizin: $DST)"
