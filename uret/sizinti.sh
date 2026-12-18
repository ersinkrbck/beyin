#!/bin/bash
# sizinti.sh <dizin> | --depo: kişisel/proje/sır izi arar. Çıktı: bulgu satırları + "sızıntı: N".
#   <dizin>  bir paket ağacını (ya da klonu) tarar
#   --depo   git'e girecek bütün dosyaları tarar (izlenen + yok sayılmayan yeni dosyalar)
# Terim listesi uret/yasak-terimler.txt git'e girmez (gizli proje adları taşır). Liste yoksa tarama yapılamaz:
# exit 2. Biçimi: satır başına bir genişletilmiş regex, # ile başlayan satır yorum.
# İstisnalar (bilerek var): LICENSE'taki yazar adı README, NOTICE, LICENSE ve beyin.md'de geçebilir; özgün motorun
# adı yalnız NOTICE'ta ve türetilmiş dosyaların kaynak satırında.
set -u
KOK=$(CDPATH= cd "$(dirname "$0")/.." && pwd)
L="$KOK/uret/yasak-terimler.txt"
[ -s "$L" ] || { echo "terim listesi yok: $L (git'e girmez; kendi listeni yaz). Tarama yapılmadı." >&2; exit 2; }
DESEN=$(grep -v '^#' "$L" | grep -v '^$' | paste -sd'|' -)
YAZAR=$(sed -n 's/^Copyright (c) [0-9]* //p' "$KOK/LICENSE" | head -n 1)
C=$(mktemp); trap 'rm -f "$C"' EXIT
# LC_ALL=C: Türkçe yerelde -i, ı/i'yi eşitleyip yanlış alarm veriyor
case "${1:?dizin ya da --depo}" in
  --depo) ( cd "$KOK" && git ls-files -z -co --exclude-standard \
              | while IFS= read -r -d '' f; do [ -f "$f" ] && printf './%s\0' "$f"; done \
              | LC_ALL=C xargs -0 grep -nHIiE "$DESEN" ) ;;
  *) LC_ALL=C grep -rnIiE --exclude-dir=.git "$DESEN" "$1" ;;
esac \
  | grep -vE "^[^:]*/(README\.md|LICENSE|beyin\.md):[0-9]+:.*$YAZAR" \
  | grep -vE '^[^:]*/NOTICE:' \
  | grep -vE 'Kaynağı: [a-z]+ 2\.3\.0 \(MIT' \
  | grep -vE '^[^:]*/(_sir_suzgec|test_sir_suzgec)\.py:[0-9]+:.*(sk-[a]nt-|PRIVATE [K]EY|AI[z]a)' \
  > "$C" || :
cut -c1-200 "$C"
echo "sızıntı: $(wc -l < "$C" | tr -d ' ')"
