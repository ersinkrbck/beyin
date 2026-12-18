#!/bin/bash
# paketle.sh: kurulum dosyaları → dist/beyin-<ana.alt>-<tarih>.zip (git kullanmayan biri için; asıl dağıtım depodur).
# MODULLER.md'yi yeniden üretir, önbellekleri temizler; pakette ya da git'e girecek dosyalarda sızıntı varsa durur.
set -eu
KOK=$(CDPATH= cd "$(dirname "$0")/.." && pwd); cd "$KOK"
PAKET=(README.md LICENSE NOTICE MODULLER.md MOTOR-NOTLARI.md CHANGELOG.md beyin.md kur.sh vault home moduller)
SURUM=$(cut -d. -f1,2 < vault/.beyin-version)
AD="beyin-$SURUM"
ZIP="$KOK/dist/$AD-$(date +%Y-%m-%d).zip"

python3 uret/moduller_md.py
find vault home moduller \( -name __pycache__ -o -name '*.pyc' -o -name '.DS_Store' \) -prune -exec rm -rf {} +
S=$(mktemp -d "${TMPDIR:-/tmp}/beyin-paket.XXXXXX"); trap 'rm -rf "$S"' EXIT
mkdir "$S/$AD"; cp -a "${PAKET[@]}" "$S/$AD/"
for hedef in "$S/$AD" --depo; do
  R=$(uret/sizinti.sh "$hedef") || { echo "PAKETLENMEDİ: sızıntı taraması koşmadı"; exit 1; }
  [ "$(printf '%s\n' "$R" | tail -n 1)" = "sızıntı: 0" ] || { printf '%s\n' "$R"; echo "PAKETLENMEDİ: sızıntı ($hedef)"; exit 1; }
done
if git ls-files -co --exclude-standard | grep -q 'yasak-terimler'; then echo "PAKETLENMEDİ: terim listesi git'e girecek"; exit 1; fi
mkdir -p dist; rm -f "$ZIP"
( cd "$S" && zip -qr -X "$ZIP" "$AD" )
echo "$ZIP  $(du -h "$ZIP" | cut -f1)  $(unzip -Z1 "$ZIP" | grep -vc '/$') dosya  sızıntı 0 (paket ve depo)"
