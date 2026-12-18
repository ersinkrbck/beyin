#!/usr/bin/env python3
"""Sır süzgeci: vault'a yazılan metindeki API anahtarı, özel anahtar, parola gibi değerleri maskeler (bize özgü).

Tam sızıntı önleme aracı
değildir: yalnız tanınan biçimleri yakalar. Değer `[REDACTED:<tür>]` ile değişir; etiket ve bağlam korunur.

Kullanım:
  from _sir_suzgec import maskele      # metin, sayı = maskele(metin)
  _sir_suzgec.py tara <dosya|dizin>...  # yalnız sayar, değer basmaz (beyin-doktor)
  _sir_suzgec.py maskele <dosya>...     # dosyayı yerinde maskeler, sayıyı basar

Uygulandığı yerler: flush.py `_append_daily`, import-history.py part yazımı, compile.py `_promote_changes`
(`[BEYIN-PATCH sir]`).
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

# (tür, desen, maskelenecek grup). Grup 0 → bütün eşleşme.
_DESENLER: list[tuple[str, re.Pattern[str], int]] = [
    (
        "private-key",
        re.compile(
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?(?:-----END [A-Z0-9 ]*PRIVATE KEY-----|(?=[\"'`]|\n\n|\Z))",
            re.S,
        ),
        0,
    ),
    ("anthropic", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{20,}"), 0),
    ("openai", re.compile(r"\bsk-(?:proj-)?(?=[A-Za-z0-9_\-]*\d)[A-Za-z0-9_\-]{20,}"), 0),
    ("google-api", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}"), 0),
    ("github", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})"), 0),
    ("slack", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}"), 0),
    ("aws", re.compile(r"\bAKIA[0-9A-Z]{16}\b"), 0),
    ("huggingface", re.compile(r"\bhf_[A-Za-z0-9]{30,}\b"), 0),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"), 0),
    # şema://kullanıcı:PAROLA@host
    ("url-parola", re.compile(r"\b[a-z][a-z0-9+.\-]*://[^\s:/@\"'`]+:([^\s@/\"'`]{3,})@"), 1),
    # ENV_ADI_KEY=değer, export X_TOKEN="değer"
    (
        "atama",
        re.compile(
            r"\b[A-Z][A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD|PWD)[A-Z0-9_]*[ \t]*(?:=|:)[ \t]*[\"'`]?([^\s\"'`,;]{8,})"
        ),
        1,
    ),
    # password: değer, şifre = değer, api_key: değer …
    (
        "etiketli",
        re.compile(
            r"(?i)\b(?:password|passwd|parola(?:sı|m)?|şifre(?:si|m)?|api[_-]?key|apikey|client[_-]?secret|"
            r"secret|access[_-]?token|auth[_-]?token|token)\b[ \t]*[:=][ \t]*[\"'`]?([^\s\"'`,;]{8,})"
        ),
        1,
    ),
]

# Değer gibi görünen ama değer olmayanlar: ortam değişkeni adı, değişken başvurusu, yer tutucu, zaten maskeli.
# Küçük harfli tek sözcük + nokta ("Şifre: değiştirilmedi.") durum cümlesidir.
_DEGER_DEGIL = re.compile(
    r"^(?:[A-Z0-9_]+|\$.*|\{.*|<.*|\[REDACTED.*|process\.env.*|os\.environ.*|\*+|[a-zçğıöşü]+\.)$"
)


def maskele(metin: str) -> tuple[str, int]:
    """Tanınan sırları `[REDACTED:<tür>]` ile değiştirir. (yeni metin, maskelenen sayısı) döner."""
    toplam = 0
    for tur, desen, grup in _DESENLER:
        etiket = f"[REDACTED:{tur}]"

        def _degistir(m: re.Match[str]) -> str:
            nonlocal toplam
            deger = m.group(grup)
            if grup and _DEGER_DEGIL.match(deger):
                return m.group(0)
            toplam += 1
            if grup == 0:
                return etiket
            bas, son = m.start(grup) - m.start(0), m.end(grup) - m.start(0)
            tam = m.group(0)
            return tam[:bas] + etiket + tam[son:]

        metin = desen.sub(_degistir, metin)
    return metin, toplam


def say(metin: str) -> int:
    return maskele(metin)[1]


def maskele_dosya(yol: Path) -> int:
    """Dosyayı yerinde (atomik) maskeler; maskelenen sayısını döner. Değişiklik yoksa dokunmaz."""
    eski = yol.read_text(encoding="utf-8", errors="surrogateescape")
    yeni, n = maskele(eski)
    if n:
        gecici = yol.with_name(f".{yol.name}.sir.tmp")
        gecici.write_text(yeni, encoding="utf-8", errors="surrogateescape")
        os.chmod(gecici, yol.stat().st_mode & 0o777)
        os.replace(gecici, yol)
    return n


def _md_dosyalari(yollar: list[str]):
    for y in map(Path, yollar):
        if y.is_dir():
            yield from sorted(p for p in y.rglob("*.md") if p.is_file() and not p.is_symlink())
        elif y.is_file():
            yield y


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("tara", "maskele"):
        print(__doc__)
        return 2
    eylem, yollar = argv[0], argv[1:]
    toplam = dosya = 0
    for p in _md_dosyalari(yollar):
        if eylem == "tara":
            n = say(p.read_text(encoding="utf-8", errors="replace"))
        else:
            n = maskele_dosya(p)
        if n:
            dosya += 1
            toplam += n
            print(f"{n:4}  {p}")
    print(f"{'bulunan' if eylem == 'tara' else 'maskelenen'}: {toplam} değer, {dosya} dosya")
    return 1 if (eylem == "tara" and toplam) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
