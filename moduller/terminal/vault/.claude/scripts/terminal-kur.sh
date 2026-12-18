#!/bin/bash
# Terminal çalışma alanı kurulumu (root'suz): zellij, bat, delta, starship, UbuntuMono Nerd Font.
# İdempotent: var olan binary/font atlanır. Yalnız indirir ve ~/.local/bin, ~/.local/share/fonts'a koyar;
# tema, hook ve zshrc değişiklikleri ayrı adımlarda (bkz. 🛠️ 600-Arsenal/terminal.md).
# Kullanım: terminal-kur.sh [--font-atla]
set -u

BIN="$HOME/.local/bin"
FONTS="$HOME/.local/share/fonts"
TMP="${TMPDIR:-/tmp}/beyin-terminal-kur.$$"
mkdir -p "$BIN" "$FONTS" "$TMP"
trap 'rm -rf "$TMP"' EXIT

ZELLIJ_V="v0.45.1"
BAT_V="v0.26.1"
DELTA_V="0.19.2"
STARSHIP_V="v1.26.0"
NERD_V="v3.5.1"

FONT_ATLA=0
[ "${1:-}" = "--font-atla" ] && FONT_ATLA=1

indir() {  # indir <url> <hedef>
  curl -fsSL --retry 3 --retry-delay 2 --max-time 600 -o "$2" "$1"
}

kur_zellij() {
  if [ -x "$BIN/zellij" ]; then echo "atla: zellij ($("$BIN/zellij" --version))"; return; fi
  indir "https://github.com/zellij-org/zellij/releases/download/$ZELLIJ_V/zellij-x86_64-unknown-linux-musl.tar.gz" "$TMP/zellij.tgz" || { echo "HATA: zellij indirilemedi"; return 1; }
  tar -xzf "$TMP/zellij.tgz" -C "$TMP" zellij && install -m 755 "$TMP/zellij" "$BIN/zellij"
  echo "kuruldu: zellij $("$BIN/zellij" --version)"
}

kur_bat() {
  if [ -x "$BIN/bat" ]; then echo "atla: bat ($("$BIN/bat" --version))"; return; fi
  local d="bat-$BAT_V-x86_64-unknown-linux-gnu"
  indir "https://github.com/sharkdp/bat/releases/download/$BAT_V/$d.tar.gz" "$TMP/bat.tgz" || { echo "HATA: bat indirilemedi"; return 1; }
  tar -xzf "$TMP/bat.tgz" -C "$TMP" "$d/bat" && install -m 755 "$TMP/$d/bat" "$BIN/bat"
  echo "kuruldu: bat $("$BIN/bat" --version)"
}

kur_delta() {
  if [ -x "$BIN/delta" ]; then echo "atla: delta ($("$BIN/delta" --version))"; return; fi
  local d="delta-$DELTA_V-x86_64-unknown-linux-gnu"
  indir "https://github.com/dandavison/delta/releases/download/$DELTA_V/$d.tar.gz" "$TMP/delta.tgz" || { echo "HATA: delta indirilemedi"; return 1; }
  tar -xzf "$TMP/delta.tgz" -C "$TMP" "$d/delta" && install -m 755 "$TMP/$d/delta" "$BIN/delta"
  echo "kuruldu: delta $("$BIN/delta" --version)"
}

kur_starship() {
  if [ -x "$BIN/starship" ]; then echo "atla: starship ($("$BIN/starship" --version | head -1))"; return; fi
  local d="starship-x86_64-unknown-linux-gnu"
  indir "https://github.com/starship/starship/releases/download/$STARSHIP_V/$d.tar.gz" "$TMP/starship.tgz" || { echo "HATA: starship indirilemedi"; return 1; }
  tar -xzf "$TMP/starship.tgz" -C "$TMP" starship && install -m 755 "$TMP/starship" "$BIN/starship"
  echo "kuruldu: starship $("$BIN/starship" --version | head -1)"
}

kur_font() {
  [ "$FONT_ATLA" = 1 ] && { echo "atla: font (--font-atla)"; return; }
  if fc-list : family 2>/dev/null | grep -q "UbuntuMono Nerd Font"; then echo "atla: UbuntuMono Nerd Font zaten var"; return; fi
  indir "https://github.com/ryanoasis/nerd-fonts/releases/download/$NERD_V/UbuntuMono.zip" "$TMP/font.zip" || { echo "HATA: font indirilemedi"; return 1; }
  mkdir -p "$FONTS/UbuntuMonoNerd"
  # Yalnız normal genişlik, NL (No Ligatures) ve Propo varyantları atlanır: 4 dosya.
  unzip -qo "$TMP/font.zip" 'UbuntuMonoNerdFont-*.ttf' -d "$FONTS/UbuntuMonoNerd"
  fc-cache -f "$FONTS" >/dev/null 2>&1
  echo "kuruldu: $(ls "$FONTS/UbuntuMonoNerd" | wc -l) font dosyası"
}

rc=0
kur_zellij  || rc=1
kur_bat     || rc=1
kur_delta   || rc=1
kur_starship|| rc=1
kur_font    || rc=1

echo "--- özet"
for t in zellij bat delta starship; do
  command -v "$t" >/dev/null 2>&1 && echo "ok  $t -> $(command -v "$t")" || { echo "YOK $t"; rc=1; }
done
fc-list : family 2>/dev/null | grep -q "UbuntuMono Nerd Font" && echo "ok  font" || echo "YOK font"
exit $rc
