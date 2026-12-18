#!/bin/bash
# Sağ panel: Claude'un son dokunduğu dosyayı gösterir (zellij "claude" layout'unun sağ bölmesi).
# Durum dosyasını (panel-post.sh yazar) 0,5 s'de bir yoklar; inotifywait yok.
# Kullanım: beyin-panel            → izleme modu
#           beyin-panel <dosya> [satır] → tek seferlik göster (Codex/agy için elle)
set -u

STATE_DIR="${XDG_RUNTIME_DIR:-/tmp}/beyin-panel/${ZELLIJ_SESSION_NAME:-default}"
CUR="$STATE_DIR/current"
mkdir -p "$STATE_DIR"

goster() {  # goster <araç> <dosya> <satır>
  local arac=$1 dosya=$2 satir=${3:-0}
  local h=${LINES:-$(tput lines 2>/dev/null || echo 40)}
  local w=${COLUMNS:-$(tput cols 2>/dev/null || echo 80)}
  clear
  if [ ! -f "$dosya" ]; then
    printf '\033[1;33m%s\033[0m  %s\n(dosya yok)\n' "$arac" "$dosya"
    return
  fi
  local top=$((h - 3)); [ "$top" -lt 5 ] && top=5
  local n; n=$(wc -l < "$dosya")
  local bas=1
  if [ "$satir" -gt 0 ] 2>/dev/null; then
    bas=$((satir - top / 3)); [ "$bas" -lt 1 ] && bas=1
  fi
  local son=$((bas + top - 1)); [ "$son" -gt "$n" ] && son=$n
  printf '\033[1;36m%s\033[0m  %s  \033[2m(%s-%s / %s)\033[0m\n' "$arac" "${dosya/#$HOME/\~}" "$bas" "$son" "$n"
  local hl=(); [ "$satir" -gt 0 ] 2>/dev/null && hl=(--highlight-line "$satir")
  bat --color=always --paging=never --style=numbers --terminal-width "$w" \
      --line-range "$bas:$son" "${hl[@]}" "$dosya" 2>/dev/null | head -n "$top"
}

if [ $# -ge 1 ]; then
  goster elle "$1" "${2:-0}"
  exit 0
fi

printf '\033[2mbeyin-panel: bekleniyor (%s)\033[0m\n' "$STATE_DIR"
last=""
while :; do
  if [ -f "$CUR" ]; then
    stamp=$(stat -c %Y "$CUR" 2>/dev/null || echo 0)
    if [ "$stamp" != "$last" ]; then
      last=$stamp
      IFS=$'\t' read -r arac dosya satir < "$CUR" || :
      [ -n "${dosya:-}" ] && goster "$arac" "$dosya" "${satir:-0}"
    fi
  fi
  sleep 0.5
done
