#!/bin/bash
[ -n "${BEYIN_INVOKED_BY:-}" ] && exit 0
# PostToolUse (Read|Edit|Write|Bash): sağ panele "araç<TAB>dosya<TAB>satır" yaz; dosya değiştiyse zellij'de
# yüzen, odak çalmayan (--no-focus) bir diff pop-up'ı aç. zellij dışında yalnız durum dosyası yazılır.
# Bash: panel-pre.sh'nin kopyaladığı dosyalar karşılaştırılır; değişen varsa yazma, yoksa okuma komutuysa gösterim.
# Pop-up yeni prompt/yazma/oturum sonuna kadar açık kalır (panel-kapat.sh); BEYIN_POPUP_SN=N verilirse N s sonra kapanır. Terminal düzeni: 🛠️ 600-Arsenal/terminal.md
set -u
STATE_DIR="${XDG_RUNTIME_DIR:-/tmp}/beyin-panel/${ZELLIJ_SESSION_NAME:-default}"
mkdir -p "$STATE_DIR" 2>/dev/null || exit 0
HOOK_DIR=$(CDPATH= cd "$(dirname "$0")" 2>/dev/null && pwd)

IFS=$'\t' read -r ARAC DOSYA IPUCU < <(python3 "$HOOK_DIR/_panel_yol.py" 2>/dev/null)
[ -n "${DOSYA:-}" ] || exit 0

SATIR=0; BEFORE=""; YAZMA=0
case "$ARAC" in
  Read)  SATIR=${IPUCU:-1} ;;
  Write) SATIR=1; YAZMA=1 ;;
  Edit)  YAZMA=1; [ -n "${IPUCU:-}" ] && [ -f "$DOSYA" ] && SATIR=$(grep -nF -m1 -- "$IPUCU" "$DOSYA" 2>/dev/null | cut -d: -f1) ;;
  Bash)
    OKUMA=${IPUCU%%:*}; SATIR=${IPUCU#*:}
    IFS='|' read -ra LISTE <<< "$DOSYA"; DOSYA=""
    for f in "${LISTE[@]}"; do            # değişen ilk dosya → yazma
      h=$(printf '%s' "$f" | sha1sum | cut -c1-16)
      if [ -f "$STATE_DIR/before.d/$h" ] && ! cmp -s "$STATE_DIR/before.d/$h" "$f"; then
        DOSYA=$f; BEFORE="$STATE_DIR/before.d/$h"; YAZMA=1; ARAC="Bash yazdı"
        SATIR=$(diff "$BEFORE" "$f" 2>/dev/null | grep -m1 -oE '^[0-9]+(,[0-9]+)?[acd]([0-9]+)' | grep -oE '[0-9]+$'); break
      fi
    done
    if [ -z "$DOSYA" ]; then
      [ "$OKUMA" = 1 ] || exit 0          # ne yazdı ne okudu (ls, git status...) → sessiz
      DOSYA=${LISTE[0]}; ARAC="Bash okudu"
    fi ;;
  *) exit 0 ;;
esac
case "$SATIR" in ''|*[!0-9]*) SATIR=0 ;; esac

printf '%s\t%s\t%s\n' "$ARAC" "$DOSYA" "$SATIR" > "$STATE_DIR/current.tmp" && mv -f "$STATE_DIR/current.tmp" "$STATE_DIR/current"

# Pop-up: yalnız yazma, yalnız zellij içinde
[ "$YAZMA" = 1 ] || exit 0
[ -n "${ZELLIJ_SESSION_NAME:-}" ] || exit 0
command -v zellij >/dev/null 2>&1 || exit 0

if [ -z "$BEFORE" ]; then                 # Edit/Write: panel-pre.sh tek dosya kopyaladı
  h=$(printf '%s' "$DOSYA" | sha1sum | cut -c1-16); BEFORE="$STATE_DIR/before.d/$h"
  [ -f "$BEFORE" ] || : > "$BEFORE"
fi
cp -f "$DOSYA" "$STATE_DIR/after" 2>/dev/null || exit 0
cmp -s "$BEFORE" "$STATE_DIR/after" && exit 0   # fark yoksa pop-up yok
SN=${BEYIN_POPUP_SN:-0}; [ "$SN" -gt 0 ] 2>/dev/null && BEKLE="sleep $SN" || BEKLE="sleep infinity"

if [ -f "$STATE_DIR/popup.id" ]; then      # önceki pop-up açıksa kapat
  zellij action close-pane --pane-id "$(cat "$STATE_DIR/popup.id")" >/dev/null 2>&1 || :
  rm -f "$STATE_DIR/popup.id"
fi
cp -f "$BEFORE" "$STATE_DIR/before" 2>/dev/null
AD="diff: $(basename "$DOSYA")"
PID=$(zellij action new-pane --floating --pinned true --no-focus --close-on-exit --name "$AD" \
      --x 42% --y 3% --width 56% --height 60% \
      -- bash -c "delta --dark --paging=never --line-numbers --file-style omit --hunk-header-style omit \
                    '$STATE_DIR/before' '$STATE_DIR/after' 2>/dev/null | head -n 200; $BEKLE" 2>/dev/null)
[ -n "$PID" ] && printf '%s\n' "$PID" > "$STATE_DIR/popup.id"
exit 0
