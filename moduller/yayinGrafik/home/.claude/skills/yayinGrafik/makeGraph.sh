#!/bin/bash
# yayinGrafik — standalone PGFplots .tex -> PDF (+ PNG)
# Kullanim: bash makeGraph.sh <dosya.tex> [dpi]
# Bagimlilik: pdflatex (TeX Live/MacTeX) + pgfplots. PNG icin pdftoppm / magick /
# convert / gs / sips arasindan bulunani kullanir. sudo GEREKMEZ.
set -e

f="$1"; dpi="${2:-600}"
[ -n "$f" ] || { echo "Kullanim: bash makeGraph.sh <dosya.tex> [dpi]"; exit 2; }
[ -f "$f" ] || { echo "Dosya yok: $f"; exit 1; }

command -v pdflatex >/dev/null 2>&1 || {
  echo "HATA: pdflatex bulunamadi. TeX Live / MacTeX kurun (pgfplots dahil)."; exit 1; }

dir=$(cd "$(dirname "$f")" && pwd)
base=$(basename "$f" .tex)
cd "$dir"

echo "Derleniyor: $base.tex"
if ! pdflatex -interaction=nonstopmode -halt-on-error "$base.tex" >/dev/null 2>&1; then
  echo "DERLEME HATASI. Son log satirlari:"
  tail -25 "$base.log" 2>/dev/null
  exit 1
fi
[ -f "$base.pdf" ] || { echo "HATA: PDF uretilemedi."; exit 1; }
echo "PDF  -> $dir/$base.pdf"

# PDF -> PNG: ilk bulunan donusturucu (kalite icin yuksek dpi)
png_ok=0
if command -v pdftoppm >/dev/null 2>&1; then
  pdftoppm -png -r "$dpi" -singlefile "$base.pdf" "$base" && png_ok=1
elif command -v magick >/dev/null 2>&1; then
  magick -density "$dpi" "$base.pdf" -quality 100 -background white -alpha remove "$base.png" && png_ok=1
elif command -v convert >/dev/null 2>&1; then
  convert -density "$dpi" "$base.pdf" -quality 100 -background white -alpha remove "$base.png" && png_ok=1
elif command -v gs >/dev/null 2>&1; then
  gs -dSAFER -dBATCH -dNOPAUSE -sDEVICE=png16m -r"$dpi" -sOutputFile="$base.png" "$base.pdf" >/dev/null 2>&1 && png_ok=1
elif command -v sips >/dev/null 2>&1; then
  sips -s format png "$base.pdf" --out "$base.png" >/dev/null 2>&1 && png_ok=1
fi

if [ "$png_ok" = "1" ]; then
  echo "PNG  -> $dir/$base.png (${dpi} dpi)"
else
  echo "Not: PNG donusturucu bulunamadi (pdftoppm / magick / gs onerilir)."
  echo "     Sorun degil — olusan PDF'i gonderebilirsiniz."
fi

rm -f "$base.aux" "$base.log"
