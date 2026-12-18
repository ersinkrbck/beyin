#!/bin/bash
# canli-fark.sh: canlı vault'un (varsayılan ~/Beyin) motor dosyalarını paket kaynağıyla karşılaştırır. Hiçbir şey
# kopyalamaz; yalnız raporlar. Canlıda bir düzeltme yapıldıysa pakete elle, genelleştirerek taşınır (kişisel
# değer, proje adı, mutlak yol pakete girmez; sonra uret/sizinti.sh).
set -u
KOK=$(CDPATH= cd "$(dirname "$0")/.." && pwd)
CANLI="${1:-$HOME/Beyin}"
printf '%-55s %s\n' "dosya" "farklı satır (canlı ↔ paket)"
for d in hooks scripts; do
  for f in "$CANLI/.claude/$d"/*; do
    [ -f "$f" ] || continue; rel=".claude/$d/$(basename "$f")"
    case "$rel" in *.pyc|*/__pycache__*) continue ;; esac
    p=$(ls "$KOK/vault/$rel" "$KOK"/moduller/*/vault/"$rel" 2>/dev/null | head -n 1)
    if [ -z "$p" ]; then printf '%-55s %s\n' "$rel" "pakette yok"; continue; fi
    n=$(diff "$f" "$p" | grep -c '^[<>]')
    [ "$n" -gt 0 ] && printf '%-55s %s\n' "$rel" "$n  ($(echo "$p" | sed "s#$KOK/##"))"
  done
done
