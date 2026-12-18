#!/usr/bin/env python3
"""Companion arşivi: Last-Session.md'nin eski kartlarını ve Threads.md'nin eski kapanmış konularını aylık arşive taşır.

Beyin'e özgü dosya.

Kullanım:
  python3 .claude/scripts/companion_arsiv.py              # dry-run: ne taşınacağını söyler, yazmaz
  python3 .claude/scripts/companion_arsiv.py --apply      # taşır
  seçenekler: --gun 30 (kalma penceresi), --en-az 20 (her durumda kalan en yeni kart sayısı)

Kurallar:
  Last-Session: son --gun günün kartları ve en yeni --en-az kart kalır. Eskiler (`## Previous Sessions` altındakiler
  dahil) `🔮 850-Companion/Arşiv/Last-Session-YYYY-MM.md`'ye kart tarihinin ayına göre taşınır. Tarihsiz kart kalır.
  Threads: `## Closed Threads` altında Status satırındaki ilk tarihi --gun günden eski konular
  `Arşiv/Threads-kapanan.md`'ye taşınır. `## Active Threads`'e dokunulmaz; orada kapanmış görünenler yalnız listelenir.
Güvenlik: önce arşiv, sonra ana dosya yazılır (yarıda kesilirse kopya kalır, kayıp olmaz). Okuma ile yazma arasında
ana dosya değiştiyse (paralel oturum) hiçbir şey yazılmadan durur. Kayıpsızlık: taşınan + kalan bloklar özgün
bloklarla bayt bayt aynı olmalı, değilse durur. Arşiv dosyaları vektör indeksine girer (vektor_sync.py).
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
import tempfile
from pathlib import Path

VAULT = Path(__file__).resolve().parent.parent.parent
COMP = VAULT / "🔮 850-Companion"
ARSIV = COMP / "Arşiv"
TARIH = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def _bloklara_bol(metin: str, baslik: re.Pattern[str]) -> tuple[str, list[str]]:
    """(baştaki metin, bloklar). Her blok başlık satırıyla başlar, sonraki başlığa kadar sürer."""
    satirlar = metin.splitlines(keepends=True)
    bas, bloklar = [], []
    for s in satirlar:
        if baslik.match(s):
            bloklar.append(s)
        elif bloklar:
            bloklar[-1] += s
        else:
            bas.append(s)
    return "".join(bas), bloklar


def _tarih(blok: str) -> dt.date | None:
    m = TARIH.search(blok.splitlines()[0])
    if not m:
        return None
    try:
        return dt.date(int(m[1]), int(m[2]), int(m[3]))
    except ValueError:
        return None


def last_session_plani(metin: str, sinir: dt.date, en_az: int):
    """(yeni metin, {ay: [kart]}). `## Previous Sessions` başlığı yerinde kalır."""
    ust, alt = metin, ""
    i = metin.find("\n## Previous")
    if i >= 0:
        ust, alt = metin[: i + 1], metin[i + 1 :]
    bas, kartlar = _bloklara_bol(ust, re.compile(r"^## Session:"))
    alt_bas, alt_kartlar = _bloklara_bol(alt, re.compile(r"^## Session:")) if alt else ("", [])
    kalan, tasinan = [], {}
    for sira, k in enumerate(kartlar):
        t = _tarih(k)
        if sira < en_az or t is None or t >= sinir:
            kalan.append(k)
        else:
            tasinan.setdefault(f"{t:%Y-%m}", []).append(k)
    alt_kalan = []
    for k in alt_kartlar:
        t = _tarih(k)
        if t is None or t >= sinir:
            alt_kalan.append(k)
        else:
            tasinan.setdefault(f"{t:%Y-%m}", []).append(k)
    yeni = bas + "".join(kalan) + alt_bas + "".join(alt_kalan)
    return yeni, tasinan, kartlar + alt_kartlar, kalan + alt_kalan


def threads_plani(metin: str, sinir: dt.date):
    i = metin.find("\n## Closed Threads")
    if i < 0:
        return metin, [], [], []
    ust, alt = metin[: i + 1], metin[i + 1 :]
    alt_bas, konular = _bloklara_bol(alt, re.compile(r"^### "))
    kalan, tasinan = [], []
    for k in konular:
        durum = next((s for s in k.splitlines() if s.startswith("**Status:**")), "")
        m = TARIH.search(durum)
        t = dt.date(int(m[1]), int(m[2]), int(m[3])) if m else None
        (tasinan if t and t < sinir else kalan).append(k)
    return ust + alt_bas + "".join(kalan), tasinan, konular, kalan


def aktifte_kapanmis(metin: str) -> list[str]:
    i, j = metin.find("## Active"), metin.find("\n## Closed")
    _, konular = _bloklara_bol(metin[i:j] if i >= 0 else "", re.compile(r"^### "))
    out = []
    for k in konular:
        durum = next((s for s in k.splitlines() if s.startswith("**Status:**")), "")
        if re.search(r"✅|Kapandı|Kapatıldı|🟢 Tamam", durum):
            out.append(k.splitlines()[0].removeprefix("### ").strip())
    return out


def _atomik_yaz(yol: Path, metin: str) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    fd, gecici = tempfile.mkstemp(dir=yol.parent, prefix=f".{yol.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as h:
            h.write(metin)
        if yol.exists():
            os.chmod(gecici, yol.stat().st_mode & 0o777)
        os.replace(gecici, yol)
    finally:
        if os.path.exists(gecici):
            os.unlink(gecici)


def _arsive_ekle(yol: Path, baslik: str, bloklar: list[str]) -> str:
    eski = yol.read_text(encoding="utf-8") if yol.exists() else f"# {baslik}\n\n"
    yeni = [b for b in bloklar if b not in eski]
    if not eski.endswith("\n"):
        eski += "\n"
    return eski + "".join(b if b.endswith("\n") else b + "\n" for b in yeni)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--gun", type=int, default=30)
    ap.add_argument("--en-az", type=int, default=20)
    a = ap.parse_args()
    sinir = dt.date.today() - dt.timedelta(days=a.gun)

    ls_yol, th_yol = COMP / "Last-Session.md", COMP / "Threads.md"
    ls_mt, th_mt = ls_yol.stat().st_mtime_ns, th_yol.stat().st_mtime_ns
    ls, th = ls_yol.read_text(encoding="utf-8"), th_yol.read_text(encoding="utf-8")

    ls_yeni, ls_tas, ls_tum, ls_kal = last_session_plani(ls, sinir, a.en_az)
    th_yeni, th_tas, th_tum, th_kal = threads_plani(th, sinir)

    # Kayıpsızlık: kalan + taşınan = özgün (sıra dahil olmayan çoklu küme), metin farkı tam taşınan bayt kadar.
    tasinan_ls = [k for ay in ls_tas.values() for k in ay]
    if sorted(ls_kal + tasinan_ls) != sorted(ls_tum) or len(ls) - len(ls_yeni) != sum(map(len, tasinan_ls)):
        print("DUR: Last-Session kayıpsızlık denetimi tutmadı", file=sys.stderr)
        return 3
    if sorted(th_kal + th_tas) != sorted(th_tum) or len(th) - len(th_yeni) != sum(map(len, th_tas)):
        print("DUR: Threads kayıpsızlık denetimi tutmadı", file=sys.stderr)
        return 3

    kb = lambda s: f"{len(s.encode()) / 1024:.0f} KB"  # noqa: E731
    print(f"sınır {sinir} (son {a.gun} gün) · en az {a.en_az} kart kalır · {'UYGULA' if a.apply else 'dry-run'}")
    print(f"Last-Session: {len(ls_tum)} kart → kalan {len(ls_kal)}, taşınan {len(tasinan_ls)} · {kb(ls)} → {kb(ls_yeni)}")
    for ay in sorted(ls_tas):
        print(f"  Arşiv/Last-Session-{ay}.md ← {len(ls_tas[ay])} kart")
    print(f"Threads (Closed): {len(th_tum)} konu → kalan {len(th_kal)}, taşınan {len(th_tas)} · {kb(th)} → {kb(th_yeni)}")
    kapali = aktifte_kapanmis(th)
    if kapali:
        print(f"Active'te kapanmış görünen {len(kapali)} konu (dokunulmadı, elle Closed'a alınabilir):")
        for k in kapali:
            print(f"  - {k[:100]}")

    if not a.apply:
        return 0
    if ls_yol.stat().st_mtime_ns != ls_mt or th_yol.stat().st_mtime_ns != th_mt:
        print("DUR: okuma sonrası Last-Session/Threads değişti (paralel oturum); yeniden çalıştır", file=sys.stderr)
        return 4
    for ay, kartlar in ls_tas.items():
        yol = ARSIV / f"Last-Session-{ay}.md"
        _atomik_yaz(yol, _arsive_ekle(yol, f"Last-Session arşivi — {ay}", kartlar))
    if th_tas:
        yol = ARSIV / "Threads-kapanan.md"
        _atomik_yaz(yol, _arsive_ekle(yol, "Kapanmış konular arşivi", th_tas))
    if ls_yol.stat().st_mtime_ns != ls_mt or th_yol.stat().st_mtime_ns != th_mt:
        print("DUR: arşiv yazılırken ana dosya değişti; arşivde kopya var, ana dosyalar değişmedi", file=sys.stderr)
        return 4
    if ls_yeni != ls:
        _atomik_yaz(ls_yol, ls_yeni)
    if th_yeni != th:
        _atomik_yaz(th_yol, th_yeni)
    # Yazım sonrası diskten doğrulama (plan denetimi bulgusu): ana dosyalar beklenen metin, her taşınan blok arşivde.
    hata = []
    if ls_yol.read_text(encoding="utf-8") != ls_yeni or th_yol.read_text(encoding="utf-8") != th_yeni:
        hata.append("ana dosya beklenen metinle aynı değil")
    for ay, kartlar in ls_tas.items():
        icerik = (ARSIV / f"Last-Session-{ay}.md").read_text(encoding="utf-8")
        hata += [f"arşivde yok: {k.splitlines()[0][:60]}" for k in kartlar if k.rstrip("\n") not in icerik]
    if th_tas:
        icerik = (ARSIV / "Threads-kapanan.md").read_text(encoding="utf-8")
        hata += [f"arşivde yok: {k.splitlines()[0][:60]}" for k in th_tas if k.rstrip("\n") not in icerik]
    if hata:
        print("DOĞRULAMA HATASI:\n  " + "\n  ".join(hata), file=sys.stderr)
        return 5
    print("yazıldı ve diskten doğrulandı")
    return 0


if __name__ == "__main__":
    sys.exit(main())
