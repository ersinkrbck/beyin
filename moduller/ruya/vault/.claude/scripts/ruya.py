#!/usr/bin/env python3
"""Rüya turu [BEYIN-PATCH ruya]: haftalık, hafıza için değişiklik ÖNERİSİ raporu. Hiçbir şeyi uygulamaz.

Oturum içi hafıza yazımı iki şeyi göremez: oturumlar arası tekrar eden örüntüyü ve bayatlığı. Bu tur son günlerin
transkriptlerini ve hafıza dosyalarını birlikte okur, kanıtlı öneri çıkarır; onay kullanıcınındır.

Akış:
  1. toplama (deterministik): son N günün Claude transkriptlerinden kullanıcı mesajları, araç hataları, reddedilen
     araç çağrıları; aynı günlerin daily/ özetlerinden yalnız Claude dışı harness (agy/codex) oturumları
  2. bayatlık (deterministik): hafıza/kural dosyalarında diskte olmayan yollar, eski `modified`; ayrıca thread
     yoklaması ve crontab taraması (rapora doğrudan eklenir, LLM'e gitmez)
  3. analiz: `claude -p` — A: paket başına bulgu çıkarımı (araçsız), B: birleştirme + öneri (yalnız
     Read/Grep/Glob, hafıza dosyalarını gerektikçe okur)
  4. rapor: `🔮 850-Companion/Ruya/YYYY-MM-DD.md` (status: bekliyor)

Model yalnız Claude: BEYIN_MODEL_RUNNER ne olursa olsun transkript başka sağlayıcıya gitmez. BEYIN_GIZLI_DIZINLER'deki
oturumlar da rapora girer (özetleri zaten vault'ta); rapor vault'ta kalır.
Kullanım: ruya.py [--gun 7] [--kuru] [--dok <dosya>] [--crontab <dosya>]
  ek bölümler (deterministik): thread yoklaması (30+ gün durum yok ve projede oturum yok; ⏸️ 90+ gün),
  zamanlanmış işler (crontab: süresi dolan/tek seferlik, 30+ gün DURDURULDU, komut yok, log hatası/sessizliği)
  --kuru  LLM çağırmaz; toplama, bayatlık, yoklama ve zamanlı iş özetini basar
  --dok   derlenmiş girdiyi bu dosyaya yazar (doğrulama için; vault dışına yaz)
Ayarlar (ortam): BEYIN_RUYA_MODEL (varsayılan sonnet), BEYIN_CLAUDE (claude yolu),
  BEYIN_PROJE_KOKLERI (ek transkript kökleri, virgülle; birden çok Claude hesabı kullanıyorsan)
Cron örneği ve ayrıntı: `🛠️ 600-Arsenal/ruya.md`. Günlük: `.state/ruya.log`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

HOME = Path.home()
VAULT = Path(__file__).resolve().parent.parent.parent
COMPANION = VAULT / "🔮 850-Companion"
RAPOR_DIR = Path(os.environ.get("BEYIN_RUYA_RAPOR_DIR") or COMPANION / "Ruya")  # test için değiştirilebilir
PROJECTS = HOME / ".claude" / "projects"
PROJE_KOKLERI = [PROJECTS] + [Path(os.path.expanduser(x.strip())) for x in
                              os.environ.get("BEYIN_PROJE_KOKLERI", "").split(",") if x.strip()]
MODEL = os.environ.get("BEYIN_RUYA_MODEL") or "sonnet"
PAKET_KR = 60_000
MESAJ_KR = 600
OTURUM_MESAJ = 40
HATA_KR = 200
MODIFIED_GUN = 60
THREAD_GUN = 30        # yoklama: bu kadar gün durum yazılmamış + bu kadar gün projede oturum yok
PARK_GUN = 90          # ⏸️ thread ancak bu kadar günden sonra yoklamaya girer
DURDUR_GUN = 30        # crontab `# DURDURULDU <tarih>` satırı bu kadar günden sonra sorulur
LOG_HATA_ESIK = 3

_REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
_ETIKET = re.compile(r"<(local-command-[a-z]+|command-[a-z]+|bash-[a-z]+|task-notification)>.*?</\1>", re.S)
_YOL = re.compile(r"`((?:~/[^` ]*|/[A-Za-z][^/` ]*/[^` ]*))`")  # mutlak yol ≥2 bileşen: `/kayit` slash komutu
_RET = ("doesn't want to proceed", "was rejected", "Permission to use", "user declined", "denied")


# ---------------------------------------------------------------- toplama

def _metin(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(x.get("text", "") for x in content if isinstance(x, dict) and x.get("type") == "text")
    return ""


def _temizle(text: str) -> str:
    text = _REMINDER.sub("", text)
    text = _ETIKET.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def oturum_oku(path: Path, sinir: dt.datetime) -> dict[str, Any] | None:
    """Bir transkriptten pencere içindeki kullanıcı mesajları, araç hataları ve retler."""
    kayit: dict[str, Any] = {"id": path.stem[:8], "yol": str(path), "cwd": "", "ilk": None, "son": None,
                             "mesaj": [], "hata": [], "ret": []}
    arac: dict[str, str] = {}
    try:
        satirlar = path.open(encoding="utf-8", errors="replace")
    except OSError:
        return None
    with satirlar:
        for raw in satirlar:
            try:
                d = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if not isinstance(d, dict) or d.get("isSidechain"):
                continue
            ts = d.get("timestamp")
            try:
                zaman = dt.datetime.fromisoformat(ts.replace("Z", "+00:00")) if ts else None
            except ValueError:
                zaman = None
            if not kayit["cwd"] and d.get("cwd"):
                kayit["cwd"] = d["cwd"]
            msg = d.get("message") if isinstance(d.get("message"), dict) else {}
            if d.get("type") == "assistant":
                for x in msg.get("content") or []:
                    if isinstance(x, dict) and x.get("type") == "tool_use":
                        arac[x.get("id", "")] = x.get("name", "?")
                continue
            if d.get("type") != "user" or zaman is None or zaman < sinir:
                continue
            kayit["ilk"] = kayit["ilk"] or zaman
            kayit["son"] = zaman
            content = msg.get("content")
            if isinstance(content, list) and any(isinstance(x, dict) and x.get("type") == "tool_result" for x in content):
                for x in content:
                    if not (isinstance(x, dict) and x.get("type") == "tool_result" and x.get("is_error")):
                        continue
                    govde = _temizle(_metin(x.get("content")) if not isinstance(x.get("content"), str) else x["content"])
                    ad = arac.get(x.get("tool_use_id", ""), "?")
                    hedef = kayit["ret"] if any(r in govde for r in _RET) else kayit["hata"]
                    hedef.append(f"{ad}: {govde[:HATA_KR]}")
                continue
            if d.get("isMeta"):
                continue
            metin = _temizle(_metin(content))
            if not metin or metin.startswith("Caveat:") or metin.startswith("[Request interrupted"):
                if metin.startswith("[Request interrupted"):
                    kayit["mesaj"].append("[kullanıcı yarıda kesti]")
                continue
            kayit["mesaj"].append(metin[:MESAJ_KR])
    if len([m for m in kayit["mesaj"] if not m.startswith("[")]) < 2:
        return None
    kayit["mesaj"] = kayit["mesaj"][:OTURUM_MESAJ]
    kayit["hata"] = kayit["hata"][:15]
    kayit["ret"] = kayit["ret"][:15]
    return kayit


def transkriptler(gun: int) -> list[dict[str, Any]]:
    sinir = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=gun)
    gorulen: set[Path] = set()
    out = []
    for path in sorted(p for kok in PROJE_KOKLERI for p in kok.glob("*/*.jsonl")):
        gercek = path.resolve()
        if gercek in gorulen:
            continue
        gorulen.add(gercek)
        try:
            if dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc) < sinir:
                continue
        except OSError:
            continue
        o = oturum_oku(path, sinir)
        if o is None or o["cwd"].startswith(("/tmp", tempfile.gettempdir())):
            continue  # başsız (claude -p) koşular: flush/compile/ruya'nın kendisi
        out.append(o)
    return out


def daily_digerleri(gun: int) -> list[dict[str, Any]]:
    """daily/ içinden yalnız Claude dışı harness oturumları (Claude oturumları transkriptten geliyor)."""
    out = []
    bugun = dt.date.today()
    for i in range(gun + 1):
        tarih = bugun - dt.timedelta(days=i)
        p = VAULT / "daily" / f"{tarih:%Y-%m-%d}.md"
        if not p.exists():
            continue
        metin = p.read_text(encoding="utf-8", errors="replace")
        for blok in re.split(r"(?m)^(?=### Oturum)", metin)[1:]:
            m = re.search(r"\*\*Proje:\*\* `([^`]+)` · \*\*Harness:\*\* (\w+)", blok)
            if not m or m.group(2) == "claude":
                continue
            out.append({"tarih": f"{tarih}", "proje": m.group(1), "harness": m.group(2),
                        "metin": blok[:2500]})
    return out


# ---------------------------------------------------------------- bayatlık

def hafiza_dosyalari(cwdler: set[str]) -> list[Path]:
    dosyalar: list[Path] = []
    gorulen: set[Path] = set()

    def ekle(p: Path) -> None:
        if p.is_file() and p.resolve() not in gorulen:
            gorulen.add(p.resolve())
            dosyalar.append(p)

    ekle(HOME / ".claude" / "CLAUDE.md")
    ekle(VAULT / "CLAUDE.md")
    ekle(COMPANION / "Kurallar.md")
    ekle(COMPANION / "Threads.md")
    ekle(VAULT / "🛠️ 600-Arsenal" / "makine.md")  # isteğe bağlı; yoksa atlanır
    for p in sorted(PROJECTS.glob("*/memory/*.md")):
        ekle(p)
    for cwd in sorted(cwdler):
        ekle(Path(cwd) / "CLAUDE.md")
    return dosyalar


def bayatlik(dosyalar: list[Path]) -> list[str]:
    out = []
    eski = 0
    simdi = dt.datetime.now(dt.timezone.utc)
    for p in dosyalar:
        try:
            metin = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        ad = str(p).replace(str(HOME), "~")
        eksik = []
        for yol in sorted(set(_YOL.findall(metin))):
            if any(c in yol for c in "<>*{}$|") or "..." in yol or "…" in yol:
                continue
            gercek = Path(yol.replace("~", str(HOME), 1)) if yol.startswith("~") else Path(yol)
            if not gercek.exists():
                eksik.append(yol)
        if eksik:
            out.append(f"- `{ad}`: diskte yok → {', '.join(f'`{y}`' for y in eksik[:8])}")
        if "/memory/" in str(p) and p.name != "MEMORY.md":
            # Yaş tek başına bayatlık değil (bir tercih eskimez): yalnız alan yokluğu satır olur, eski olanlar
            # sonda tek satır sayı (bir makinede ölçüldü: 60+ gün kuralı ~100 satır gürültü üretti).
            m = re.search(r"modified:\s*(\d{4}-\d{2}-\d{2})", metin)
            if not m:
                out.append(f"- `{ad}`: `modified` alanı yok")
            elif (simdi.date() - dt.date.fromisoformat(m.group(1))).days > MODIFIED_GUN:
                eski += 1
    if eski:
        out.append(f"- (bilgi) {eski} hafıza dosyası {MODIFIED_GUN}+ gündür değişmemiş; yaş tek başına bayatlık değildir")
    return out


# ---------------------------------------------------------------- thread yoklaması ve zamanlanmış işler
# [BEYIN-PATCH ruya-zamanli]: deterministik, LLM'e gitmez, rapora olduğu gibi eklenir. Gerekçe: bir kurulumda tek
# seferlik cron satırları üç hafta ölü kaldı, log hatası fark edilmedi, 17 thread bayattı.

def _son_oturum(ad: str) -> dt.date | None:
    """Başlıktaki proje adına karşılık gelen transkript dizinindeki en yeni oturumun tarihi."""
    son = None
    hedef = "-" + ad.lower()
    for kok in PROJE_KOKLERI:
        if not kok.is_dir():
            continue
        for d in kok.iterdir():
            if not d.name.lower().endswith(hedef):
                continue
            for j in d.glob("*.jsonl"):
                try:
                    t = dt.date.fromtimestamp(j.stat().st_mtime)
                except OSError:
                    continue
                son = t if son is None or t > son else son
    return son


def thread_yoklama(bugun: dt.date | None = None) -> list[str]:
    """Yoklama satırları: durumu THREAD_GUN+ gün yazılmamış ve projesinde THREAD_GUN gündür oturum
    açılmamış aktif thread'ler; ⏸️ olanlar PARK_GUN'den sonra."""
    bugun = bugun or dt.date.today()
    try:
        metin = (COMPANION / "Threads.md").read_text(encoding="utf-8")
    except OSError:
        return []
    aktif = metin.split("## Closed", 1)[0]
    out = []
    for m in re.finditer(r"^### Thread: (.+)\n\*\*Status:\*\*\s*(\S+)\s+(?:[^\d\n]{1,20}\s)?(\d{4}-\d{2}-\d{2})\S*[ \t]*(.*)", aktif, re.M):
        baslik, isaret, tarih, kalan = m.groups()
        yas = (bugun - dt.date.fromisoformat(tarih)).days
        park = "⏸" in isaret
        if yas <= (PARK_GUN if park else THREAD_GUN):
            continue
        ad = baslik.split(" — ", 1)[0].strip()
        son = None if park else _son_oturum(ad)
        if son is not None and (bugun - son).days <= THREAD_GUN:
            continue
        oturum = f"son oturum {son}" if son else "eşleşen oturum yok"
        ozet = kalan.strip().strip(".,; ")[:100].replace("`", "")
        satir = f"- **{baslik[:70]}** · {isaret} {yas} gün · {oturum} · son durum: \"{ozet}\" · bitti / park / sürüyor?"
        out.append(satir)
    return out


def _alan(ifade: str, lo: int, hi: int) -> set[int] | None:
    out: set[int] = set()
    try:
        for parca in ifade.split(","):
            adim = 1
            if "/" in parca:
                parca, a = parca.split("/", 1)
                adim = int(a)
            if parca == "*":
                a_, b_ = lo, hi
            elif "-" in parca:
                a_, b_ = (int(x) for x in parca.split("-", 1))
            else:
                a_ = int(parca)
                b_ = hi if adim > 1 else a_
            out.update(range(a_, b_ + 1, adim))
    except ValueError:
        return None  # ad (mon, jan) ya da bilinmeyen biçim: zaman denetimi atlanır
    return out


class _Takvim:
    def __init__(self, alanlar: list[str]):
        self.dk = _alan(alanlar[0], 0, 59)
        self.sa = _alan(alanlar[1], 0, 23)
        self.gun = _alan(alanlar[2], 1, 31)
        self.ay = _alan(alanlar[3], 1, 12)
        hg = _alan(alanlar[4], 0, 7)
        self.hg = None if hg is None else {0 if x == 7 else x for x in hg}
        self.gun_serbest = alanlar[2] == "*"
        self.hg_serbest = alanlar[4] == "*"
        self.gecerli = None not in (self.dk, self.sa, self.gun, self.ay, self.hg)

    def eslesir(self, t: dt.datetime) -> bool:
        if t.minute not in self.dk or t.hour not in self.sa or t.month not in self.ay:
            return False
        g = t.day in self.gun
        h = (t.weekday() + 1) % 7 in self.hg
        if self.gun_serbest or self.hg_serbest:
            return g and h
        return g or h  # cron: ikisi de kısıtlıysa VEYA

    def son_iki(self, simdi: dt.datetime, gun: int = 15) -> list[dt.datetime]:
        t = simdi.replace(second=0, microsecond=0)
        bulunan: list[dt.datetime] = []
        for _ in range(gun * 1440):
            if self.eslesir(t):
                bulunan.append(t)
                if len(bulunan) == 2:
                    break
            t -= dt.timedelta(minutes=1)
        return bulunan


_GIZLI = re.compile(r"(?i)token|key|secret|password|bearer")
_HATA = re.compile(r"HATA|ERROR|Traceback|Exception")


def _komut_etiketi(komut: str) -> tuple[str | None, str]:
    """(betik yolu, kısa etiket)."""
    govde = re.split(r"\s>>?\s?|\s2>", komut, maxsplit=1)[0]
    try:
        parcalar = shlex.split(govde)  # tırnaklı (boşluk taşıyan) yollar
    except ValueError:
        parcalar = govde.split()
    yollar = [t for t in parcalar if t.startswith(("/", "~"))]
    betik = next((y for y in yollar if not re.match(r"(python\d?(\.\d+)?|bash|sh|zsh|env)$", Path(y).name)), None)
    betik = betik or (yollar[0] if yollar else None)
    if betik is None:
        return None, govde[:60]
    p = Path(os.path.expanduser(betik))
    return str(p), f"`{p.name}` ({str(p.parent).replace(str(HOME), '~')})"


def _log_yolu(komut: str) -> Path | None:
    m = re.search(r""">>\s*(?:"([^"]+)"|'([^']+)'|(\S+))""", komut)
    yol = next((g for g in m.groups() if g), "") if m else ""
    if not yol or "$" in yol:
        return None
    return Path(os.path.expanduser(yol))


def _log_hata(log: Path, simdi: dt.datetime) -> str | None:
    try:
        st = log.stat()
    except OSError:
        return None
    if simdi.timestamp() - st.st_mtime > 7 * 86400:
        return None
    with open(log, "rb") as f:
        f.seek(max(0, st.st_size - 400_000))
        satirlar = f.read().decode("utf-8", "replace").splitlines()[-200:]
    hatalar = [s for s in satirlar if _HATA.search(s)]
    if len(hatalar) < LOG_HATA_ESIK:
        return None
    son = hatalar[-1].strip()
    son = "(metin gizlendi)" if _GIZLI.search(son) else son[:160].replace("`", "'")
    return f"log son 200 satırda {len(hatalar)} hata satırı; sonuncusu: `{son}`"


def zamanli_tara(kaynak: str | None = None, simdi: dt.datetime | None = None) -> list[str]:
    """Crontab'ı (ya da `kaynak` dosyasını) tarar; bulgu satırları döner, hiçbir şeyi değiştirmez."""
    simdi = simdi or dt.datetime.now()
    try:
        if kaynak:
            metin = Path(kaynak).read_text(encoding="utf-8")
        else:
            r = subprocess.run(["crontab", "-l"], capture_output=True, text=True, timeout=10, check=False)
            metin = r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return []
    out = []
    onceki = ""
    for ham in metin.splitlines():
        satir = ham.strip()
        bulgular: list[str] = []
        etiket = ""
        if not satir or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", satir):
            onceki = ""
            continue
        if satir.startswith("#"):
            m = re.search(r"DURDURULDU (\d{4}-\d{2}-\d{2})", satir)
            if m:
                yas = (simdi.date() - dt.date.fromisoformat(m.group(1))).days
                _, etiket = _komut_etiketi(satir.split("#", 2)[-1])
                if yas > DURDUR_GUN:
                    bulgular.append(f"{yas} gündür `# DURDURULDU` ({m.group(1)}): sil ya da geri aç?")
            if bulgular:
                out.append(f"- {etiket}: " + "; ".join(bulgular))
            onceki = satir
            continue
        if satir.startswith("@"):
            alanlar, komut, takvim = None, satir.split(None, 1)[1] if " " in satir else "", None
        else:
            parcalar = satir.split(None, 5)
            if len(parcalar) < 6:
                onceki = ""
                continue
            alanlar, komut = parcalar[:5], parcalar[5]
            takvim = _Takvim(alanlar)
        betik, etiket = _komut_etiketi(komut)
        # a. süresi dolmuş
        m = re.search(r"#\s*SON:\s*(\d{4}-\d{2}-\d{2})", satir) or re.search(r"#\s*SON:\s*(\d{4}-\d{2}-\d{2})", onceki)
        tek = False
        if m and dt.date.fromisoformat(m.group(1)) < simdi.date():
            bulgular.append(f"`# SON: {m.group(1)}` geçti: süresi doldu, sil?")
            tek = True
        elif alanlar and re.fullmatch(r"\d+", alanlar[2]) and re.fullmatch(r"\d+", alanlar[3]):
            try:
                bu_yil = dt.date(simdi.year, int(alanlar[3]), int(alanlar[2]))
                son_t = bu_yil if bu_yil <= simdi.date() else bu_yil.replace(year=simdi.year - 1)
                sonraki = son_t.replace(year=son_t.year + 1)
                bulgular.append(f"yıllık ya da tek seferlik (gün+ay sabit): son tetik {son_t}, sonraki {sonraki}; "
                                "tek seferlikse sil?")
                tek = True
            except ValueError:
                pass
        # c. komut yok
        if betik and not Path(betik).exists():
            bulgular.append(f"komut diskte yok: `{betik.replace(str(HOME), '~')}`")
        # d. log sağlığı
        log = _log_yolu(komut)
        if log is not None:
            h = _log_hata(log, simdi)
            if h:
                bulgular.append(h)
            if not tek and takvim is not None and takvim.gecerli:
                iki = takvim.son_iki(simdi)
                if iki:
                    aralik = (iki[0] - iki[1]) if len(iki) == 2 else dt.timedelta(days=7)
                    pay = max(dt.timedelta(days=2), 3 * aralik)
                    try:
                        mt = dt.datetime.fromtimestamp(log.stat().st_mtime)
                        if mt < iki[0] - pay:
                            bulgular.append(f"log {mt:%Y-%m-%d} tarihinden beri yazılmamış, son beklenen tetik "
                                            f"{iki[0]:%Y-%m-%d %H:%M} (iş çalışıyor mu?)")
                    except OSError:
                        pass  # log yok = hiç tetiklenmedi; yeni eklenen satırdan ayırt edilemez (>> dosyayı hep açar)
        if bulgular:
            out.append(f"- {etiket}: " + "; ".join(bulgular))
        onceki = satir
    return out


def deterministik_bolum(yoklama: list[str], zamanli: list[str]) -> str:
    out = []
    if yoklama:
        out.append("## Thread yoklaması\n\nDurumu " + f"{THREAD_GUN}+ gündür yazılmamış ve projesinde {THREAD_GUN} gündür "
                   f"oturum açılmamış (⏸️ için {PARK_GUN}+ gün) aktif thread'ler. Kullanıcıya kısa liste hâlinde sorulur.\n\n"
                   + "\n".join(yoklama))
    if zamanli:
        out.append("## Zamanlanmış işler\n\nCrontab taraması (deterministik). Silme ve geri açma kullanıcıya sorulur.\n\n"
                   + "\n".join(zamanli))
    return "\n\n".join(out)


# ---------------------------------------------------------------- girdi metni

def oturum_metni(o: dict[str, Any]) -> str:
    proje = o["cwd"].replace(str(HOME), "~")
    tarih = o["ilk"].astimezone().strftime("%Y-%m-%d %H:%M") if o["ilk"] else "?"
    parca = [f"## Oturum {o['id']} · {tarih} · {proje}"]
    parca += [f"- K: {m}" for m in o["mesaj"]]
    parca += [f"- HATA {h}" for h in o["hata"]]
    parca += [f"- RET {r}" for r in o["ret"]]
    return "\n".join(parca)


def daily_metni(d: dict[str, Any]) -> str:
    return f"## {d['harness']} oturumu · {d['tarih']} · {d['proje']} (daily özeti)\n{d['metin']}"


def paketle(metinler: list[str]) -> list[str]:
    paketler, cur = [], ""
    for m in metinler:
        m = m[:PAKET_KR]
        if cur and len(cur) + len(m) > PAKET_KR:
            paketler.append(cur)
            cur = ""
        cur += m + "\n\n"
    if cur:
        paketler.append(cur)
    return paketler


# ---------------------------------------------------------------- model

PROMPT_A = """Aşağıda bir kullanıcının AI kodlama asistanıyla son günlerdeki oturumlarından kullanıcı mesajları ("K:"), araç hataları ("HATA") ve reddedilen araç çağrıları ("RET") var. Bazı bloklar başka harness'lerin
günlük özetleri. Asistanın oturumlar arasında kalıcı hafızası Markdown kural/tercih dosyalarıdır.

Görevin: hafızaya eklenmesi ya da hafızada düzeltilmesi gereken ÖRÜNTÜ adaylarını çıkarmak:
1. duzeltme: kullanıcı asistanı düzeltiyor ("hayır", "öyle değil", "yine", "tekrar söylüyorum", "bunu yapma", itiraz)
2. tercih: kullanıcı bir tercihi, olguyu ya da çalışma biçimini açıklamak zorunda kalıyor
3. arac_hatasi: aynı araç/komut aynı nedenle tekrar düşüyor
4. ret: kullanıcı bir araç çağrısını reddediyor ya da yarıda kesiyor; nedeni görünüyorsa

Yalnız gelecekteki oturumlarda da geçerli olabilecek olanları al. Tek göreve özgü talimatı ("bu dosyada şunu değiştir")
alma. Alıntı metinden BİREBİR olmalı, uydurma. Bulgu yoksa [] döndür.

Çıktı: yalnız JSON dizi, başka metin yok:
[{"tur": "duzeltme|tercih|arac_hatasi|ret", "ozet": "<tek cümle, genelleştirilmiş>",
  "oturumlar": [{"id": "<oturum kimliği>", "tarih": "<YYYY-MM-DD>", "proje": "<dizin>", "alinti": "<≤200 kr>"}]}]

--- OTURUMLAR ---
"""

PROMPT_B = """Sen kullanıcının AI asistanının hafıza bakımını yapan "rüya turu"sun. Hafızayı DEĞİŞTİRMEZSİN; kullanıcının
onaylayacağı kanıtlı ÖNERİLER yazarsın. Elinde: (1) son {gun} günün oturumlarından çıkarılmış bulgular (JSON),
(2) deterministik bayatlık taraması, (3) hafıza dosyalarının listesi. Dosyaları Read/Grep ile kendin oku.

Kurallar:
- Öneri yalnız ≥2 ayrı oturumda görülen örüntü için yapılır (bayatlık bulguları tek başına öneri olabilir).
- Önce hedef dosyayı oku. Kural zaten yazılıysa yeni öneri yapma; "Yazılı ama uyulmayan" bölümüne koy (hangi
  cümle, hangi oturumlarda çiğnendi): sorun kuralın yeri ya da ifadesi olabilir.
- Budama: önce mevcut ilkeyle karşılaştır. Düzeltme bir ilkeden çıkarılabiliyorsa yeni madde değil, o cümlenin
  netleşmesini öner. Yeni madde yalnız yeni sınır ya da yeni olgu için ve gerekçesiyle.
- Doğru dosya: genel çalışma kuralı → `~/.claude/CLAUDE.md`; vault/modeller arası → `{vault}/🔮 850-Companion/Kurallar.md`;
  projeye özel → o projenin `CLAUDE.md`'si; kullanıcı hakkında olgu → ilgili `memory/` dosyası.
- `{vault}/daily/` ve `{vault}/knowledge/` makine yazar, bunlara öneri yapma.
- Kanıttaki alıntıyı bulgulardan birebir al; sayıları (kaç oturum) bulgulardan say, tahmin etme.
- Öneri yoksa bunu açıkça yaz. Az ve sağlam öneri, çok ve zayıf öneriden iyidir.

Çıktı: yalnız Markdown, şu yapıda:

## Öneriler

### Öneri 1 — <kısa başlık>
- **Hedef:** `<dosya yolu>`
- **Tür:** ekle | düzelt | sil | bayat
- **Sıklık:** <N> oturum
- **Önerilen metin:** <eklenecek ya da yerine konacak cümle; düzelt/sil için eski cümleyi de ver>
- **Kanıt:**
  - <tarih> · <proje> · <oturum id>: "<alıntı>"
- **Gerekçe:** <bir-iki cümle>

## Yazılı ama uyulmayan
- `<dosya>`: "<kural cümlesi>" — <oturumlar ve alıntı>

## Bayatlık
<bayatlık taramasından eylem gerektirenler, her biri için öneri: güncelle / sil / doğru>

--- BULGULAR (JSON) ---
{bulgular}

--- BAYATLIK TARAMASI ---
{bayat}

--- HAFIZA DOSYALARI ---
{dosyalar}
"""


def claude_yolu() -> str | None:
    """PATH'te yoksa (cron, arka plan) bilinen kurulum yerleri, sonra nvm altındaki en yeni kurulum. claude bir node betiği: dizini PATH'e girer."""
    yol = os.environ.get("BEYIN_CLAUDE") or shutil.which("claude")
    if yol:
        return yol
    for p in (HOME / ".local/bin/claude", HOME / ".claude/local/claude", Path("/opt/homebrew/bin/claude"),
              Path("/usr/local/bin/claude")):
        if p.exists():
            return str(p)
    adaylar = sorted(HOME.glob(".nvm/versions/node/*/bin/claude"), key=lambda p: p.stat().st_mtime)
    return str(adaylar[-1]) if adaylar else None


def claude_cagir(prompt: str, araclar: str, ek_dizin: list[Path], zaman: int) -> str:
    claude = claude_yolu()
    if claude is None:
        raise RuntimeError("claude-cli yok")
    env = dict(os.environ)
    env["BEYIN_INVOKED_BY"] = "ruya"
    env["PATH"] = f"{Path(claude).parent}:{env.get('PATH', '/usr/bin:/bin')}"
    komut = [claude, "-p", "--model", MODEL, "--output-format", "text", "--safe-mode",
             "--no-session-persistence", "--tools", araclar]
    if araclar:
        komut += ["--allowedTools", *araclar.split(",")]
        for d in ek_dizin:
            komut += ["--add-dir", str(d)]
    with tempfile.TemporaryDirectory(prefix="beyin-ruya-") as tmp:
        r = subprocess.run(komut, input=prompt, capture_output=True, text=True, timeout=zaman, cwd=tmp, env=env,
                           check=False)
    if r.returncode != 0:
        raise RuntimeError(f"claude çıkış {r.returncode}: {r.stderr[-300:]}")
    return r.stdout.strip()


def sir_maskele(metin: str) -> str:
    """Rapor transkriptten birebir alıntı taşır: vault'a yazılmadan önce tanınan sırlar maskelenir (flush.py gibi)."""
    try:
        import _sir_suzgec

        return _sir_suzgec.maskele(metin)[0]
    except Exception as exc:  # noqa: BLE001 — süzgeç raporu düşürmesin, ama sessiz de kalmasın
        print(f"[ruya] ⚠ sır süzgeci çalışmadı: {type(exc).__name__}: {exc}", file=sys.stderr)
        return metin


def json_dizi(metin: str) -> list[dict[str, Any]]:
    m = re.search(r"\[.*\]", metin, re.S)
    if not m:
        return []
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        return []
    return [x for x in d if isinstance(x, dict)]


# ---------------------------------------------------------------- tur

def tur(oturumlar: list[dict], dailyler: list[dict], gun: int, kuru: bool, dok: str | None,
        yoklama: list[str], zamanli: list[str]) -> int:
    ad = "ruya"
    cwdler = {o["cwd"] for o in oturumlar if o["cwd"]}
    dosyalar = hafiza_dosyalari(cwdler)
    bayat = bayatlik(dosyalar)
    metinler = [oturum_metni(o) for o in oturumlar] + [daily_metni(d) for d in dailyler]
    paketler = paketle(metinler)
    toplam = sum(len(m) for m in metinler)
    print(f"[{ad}] oturum={len(oturumlar)} daily(agy/codex)={len(dailyler)} girdi={toplam} kr paket={len(paketler)} "
          f"hafıza dosyası={len(dosyalar)} bayatlık={len(bayat)} yoklama={len(yoklama)} zamanlı={len(zamanli)}")
    for b in bayat + yoklama + zamanli:
        print("  " + b)
    if dok:
        Path(dok).write_text("\n\n".join(metinler), encoding="utf-8")
    if kuru:
        return 0
    if not metinler and not yoklama and not zamanli:
        return 0

    govde, uyari, rc = "", "", 0
    bulgular: list[dict[str, Any]] = []
    hatali = 0
    if not metinler:
        uyari = f"son {gun} günde oturum yok, öneri aşaması koşmadı"
    else:
        for i, paket in enumerate(paketler, 1):
            try:
                bulgular += json_dizi(claude_cagir(PROMPT_A + paket, "", [], 900))
            except (RuntimeError, subprocess.TimeoutExpired) as exc:
                hatali += 1
                print(f"[{ad}] paket {i}/{len(paketler)} hata: {exc}", file=sys.stderr)
        print(f"[{ad}] A aşaması: {len(bulgular)} bulgu, {hatali}/{len(paketler)} paket hatalı")
        if hatali == len(paketler):
            uyari, rc = "⚠ öneri aşaması çalışmadı (tüm paketler hatalı, `.state/ruya.log`)", 1
        else:
            ek = [HOME / ".claude", VAULT] + [Path(c) for c in sorted(cwdler) if Path(c).is_dir()]
            prompt = PROMPT_B.format(
                gun=gun,
                vault=VAULT,
                bulgular=json.dumps(bulgular, ensure_ascii=False, indent=1)[:150_000],
                bayat="\n".join(bayat) or "(yok)",
                dosyalar="\n".join(str(p) for p in dosyalar),
            )
            try:
                govde = claude_cagir(prompt, "Read,Grep,Glob", ek, 1800)
            except (RuntimeError, subprocess.TimeoutExpired) as exc:
                print(f"[{ad}] B aşaması hata: {exc}", file=sys.stderr)
                uyari, rc = "⚠ öneri aşaması çalışmadı (B aşaması hatası, `.state/ruya.log`)", 1
    if not govde and not yoklama and not zamanli:
        print(f"[{ad}] öneri yok, yoklama ve zamanlı iş bulgusu yok: rapor yazılmadı", file=sys.stderr)
        return rc
    n_oneri = len(re.findall(r"(?m)^### Öneri", govde))
    bugun = dt.date.today()
    RAPOR_DIR.mkdir(parents=True, exist_ok=True)
    hedef = RAPOR_DIR / f"{bugun:%Y-%m-%d}.md"
    bas = (
        f"---\ntitle: Rüya raporu {bugun}\ncreated: {bugun}\nmodified: {bugun}\n"
        f"type: ruya-raporu\nstatus: bekliyor\noneri: {n_oneri}\nyoklama: {len(yoklama)}\nzamanli: {len(zamanli)}\n---\n\n"
        f"Son {gun} gün · {len(oturumlar)} Claude oturumu + {len(dailyler)} agy/codex özeti · {len(bulgular)} ham bulgu · "
        f"model {MODEL}" + (f" · ⚠ {hatali}/{len(paketler)} paket okunamadı" if hatali else "")
        + ". Hiçbir şey uygulanmadı; işleme protokolü `🔮 850-Companion/Kurallar.md` (rüya raporu).\n\n"
        + (f"{uyari}\n\n" if uyari else "")
    )
    det = deterministik_bolum(yoklama, zamanli)
    hedef.write_text(sir_maskele(bas + (det + "\n\n" if det else "") + govde + "\n"), encoding="utf-8")
    print(f"[{ad}] rapor: {hedef} ({n_oneri} öneri, {len(yoklama)} yoklama, {len(zamanli)} zamanlı iş)")
    return rc


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gun", type=int, default=7)
    ap.add_argument("--kuru", action="store_true")
    ap.add_argument("--dok")
    ap.add_argument("--crontab", help="crontab -l yerine bu dosyayı tara (test)")
    a = ap.parse_args()
    print(f"--- ruya {dt.datetime.now():%Y-%m-%d %H:%M} gun={a.gun} model={MODEL}")
    oturumlar = transkriptler(a.gun)
    dailyler = daily_digerleri(a.gun)
    rc = tur(oturumlar, dailyler, a.gun, a.kuru, a.dok, thread_yoklama(), zamanli_tara(a.crontab))
    return rc


if __name__ == "__main__":
    os.environ.setdefault("BEYIN_INVOKED_BY", "ruya")
    sys.exit(main())
