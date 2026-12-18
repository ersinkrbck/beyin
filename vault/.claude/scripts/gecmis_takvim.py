#!/usr/bin/env python3
"""Geçmiş konuşma arşivini (daily/import-*.md) gece takvimiyle derletir.

Uzun süredir yapay zekâ kullanan birinin içe aktarılan geçmişi yüzlerce parçaya çıkar. Akşam derlemesi turda
3 dosya alır (compile.py --max-calls); arşiv bu hızla aylar sürer ve o sırada yeni günlükler de sıraya girer.
Bu araç bekleyen işi sayar, "gece başına N parça, haftada M" diye bir takvim önerir, onaylanınca kullanıcının
crontab'ına tek satır ekler. Kuyruk boşalınca satır kendini siler.

  beyin takvim                                    durum + öneri (hiçbir şey yazmaz)
  beyin takvim kur [--gece 6] [--saat 03:00] [--gunler 1-5]
  beyin takvim kaldir
  (cron çağırır)  gecmis_takvim.py calis --gece N

Test için BEYIN_CRONTAB=<dosya> verilirse gerçek crontab yerine o dosya okunur/yazılır.
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import math
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
VAULT = SCRIPT_DIR.parent.parent
STATE_DIR = SCRIPT_DIR / ".state"
LOG = STATE_DIR / "takvim.log"
ETIKET = "# beyin-takvim"
DK_PARCA = 4  # bir makinede ölçüldü: Sonnet ile ~239 s/parça (150 bin karakterlik parça). Kendi makinende log'a bak.
GUN_ADI = ["Paz", "Pzt", "Sal", "Çar", "Per", "Cum", "Cmt"]  # cron sırası: 0 = Pazar


# ---------- derleyici durumu ----------
def _derleyici():
    spec = importlib.util.spec_from_file_location("beyin_derleyici", SCRIPT_DIR / "compile.py")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(SCRIPT_DIR))
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def bekleyenler() -> tuple[list[str], list[str], str]:
    """(bekleyen import parçaları, bekleyen diğer günlükler, derleyicinin son durumu)"""
    d = _derleyici()
    state_path = STATE_DIR / "compile-state.json"
    try:
        state = d.load_state(state_path)
    except (OSError, ValueError, json.JSONDecodeError):
        state = d._default_state()
    adlar = [p.name for p, _ in d.changed_daily_logs(VAULT, state["ingested"])]
    imp = [a for a in adlar if a.startswith("import-")]
    return imp, [a for a in adlar if not a.startswith("import-")], str(state.get("last_status") or "-")


# ---------- crontab ----------
def crontab_oku() -> str:
    dosya = os.environ.get("BEYIN_CRONTAB")
    if dosya:
        p = Path(dosya)
        return p.read_text(encoding="utf-8") if p.exists() else ""
    if not shutil.which("crontab"):
        raise SystemExit("crontab komutu yok. Linux: cron paketini kur; macOS'ta yerleşik.")
    r = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""  # kullanıcının crontab'ı yoksa 1 döner


def crontab_yaz(metin: str) -> None:
    dosya = os.environ.get("BEYIN_CRONTAB")
    if dosya:
        Path(dosya).write_text(metin, encoding="utf-8")
        return
    subprocess.run(["crontab", "-"], input=metin, text=True, check=True)


def takvim_satiri(metin: str) -> str | None:
    for satir in metin.splitlines():
        if satir.rstrip().endswith(ETIKET):
            return satir
    return None


def satiri_sil() -> bool:
    metin = crontab_oku()
    kalan = [s for s in metin.splitlines() if not s.rstrip().endswith(ETIKET)]
    if len(kalan) == len(metin.splitlines()):
        return False
    crontab_yaz("\n".join(kalan) + ("\n" if kalan else ""))
    return True


# ---------- takvim hesabı ----------
def gunler_coz(ifade: str) -> set[int]:
    if ifade.strip() == "*":
        return set(range(7))
    out: set[int] = set()
    for parca in ifade.split(","):
        if "-" in parca:
            a, b = (int(x) for x in parca.split("-", 1))
            out.update(range(a, b + 1))
        else:
            out.add(int(parca))
    out = {g % 7 for g in out}  # 7 = Pazar da olur
    if not out:
        raise ValueError("boş gün listesi")
    return out


def bitis(parca: int, gece: int, gunler: set[int], saat: dt.time, simdi: dt.datetime) -> tuple[int, dt.date]:
    gece_sayisi = math.ceil(parca / gece) if parca else 0
    gun = simdi.date() if simdi.time() < saat else simdi.date() + dt.timedelta(days=1)
    kalan, son = gece_sayisi, gun
    while kalan:
        if (gun.weekday() + 1) % 7 in gunler:
            kalan -= 1
            son = gun
        gun += dt.timedelta(days=1)
    return gece_sayisi, son


def ozet(parca: int, gece: int, gunler: set[int], saat: dt.time, tur: str = "gece") -> str:
    n_gece, son = bitis(parca, gece, gunler, saat, dt.datetime.now())
    gun_yazi = "her gün" if len(gunler) == 7 else ", ".join(GUN_ADI[g] for g in sorted(gunler, key=lambda g: (g - 1) % 7))
    return (
        f"{tur} başına {gece} parça ({gun_yazi}, {saat:%H:%M}) → haftada {gece * len(gunler)} parça; "
        f"{parca} parça ≈ {n_gece} {tur}, son {tur} ≈ {son:%d.%m.%Y}. "
        f"Bir ≈ {gece * DK_PARCA} dk (parça başına ~{DK_PARCA} dk, bir makinede ölçüldü)."
    )


# ---------- komutlar ----------
def cmd_durum(a: argparse.Namespace) -> int:
    imp, diger, son = bekleyenler()
    print(f"bekleyen içe aktarım parçası: {len(imp)}   bekleyen günlük: {len(diger)}   derleyicinin son durumu: {son}")
    satir = takvim_satiri(crontab_oku())
    print(f"takvim: {'KURULU → ' + satir if satir else 'kurulu değil'}")
    if LOG.exists():
        son_satirlar = LOG.read_text(encoding="utf-8", errors="replace").splitlines()[-3:]
        if son_satirlar:
            print("son turlar:\n  " + "\n  ".join(son_satirlar))
    if not imp:
        print("İçe aktarılmış geçmiş yok ya da hepsi derlenmiş; takvime gerek yok.")
        return 0
    gunler = gunler_coz(a.gunler)
    saat = dt.time.fromisoformat(a.saat)
    print("\nAkşam derlemesi tek başına (turda 3): " + ozet(len(imp) + len(diger), 3, {0, 1, 2, 3, 4, 5, 6}, dt.time(18), "akşam"))
    print("Öneri: " + ozet(len(imp) + len(diger), a.gece, gunler, saat))
    print(
        f"\nKurmak için:  beyin takvim kur --gece {a.gece} --saat {a.saat} --gunler {a.gunler}\n"
        "Her tur kendi Claude aboneliğinden pay yer; gece çalışması gündüz kullanımınla aynı saatlere düşmesin diye.\n"
        "Makine o saatte açık olmalı; kaçan gece telafi edilmez, takvim bir gün kayar."
    )
    return 0


def cmd_kur(a: argparse.Namespace) -> int:
    gunler = gunler_coz(a.gunler)
    saat = dt.time.fromisoformat(a.saat)
    if a.gece < 1:
        raise SystemExit("--gece en az 1")
    if not shutil.which("claude"):
        print("UYARI: claude bu kabukta PATH'te yok; derleme turu başarısız olur. Önce claude'u kur.")
    imp, diger, _ = bekleyenler()
    metin = crontab_oku()
    if takvim_satiri(metin):
        print("Takvim zaten kurulu; önce `beyin takvim kaldir`.")
        return 1
    py = sys.executable or "python3"
    # cron'un PATH'i dar: claude CLI bulunamaz, tur sessizce boş geçer. Kurulum anındaki PATH sabitlenir.
    yol = os.environ.get("PATH", "/usr/bin:/bin").replace("%", "\\%")  # cron'da % satır sonu demek
    gun_alani = "*" if len(gunler) == 7 else ",".join(str(g) for g in sorted(gunler))
    satir = (
        f"{saat.minute} {saat.hour} * * {gun_alani} PATH={shlex.quote(yol)} {shlex.quote(py)} "
        f"{shlex.quote(str(SCRIPT_DIR / 'gecmis_takvim.py'))} calis --gece {a.gece} {ETIKET}"
    )
    print(ozet(len(imp) + len(diger), a.gece, gunler, saat))
    crontab_yaz(metin + ("" if not metin or metin.endswith("\n") else "\n") + satir + "\n")
    print(f"crontab'a eklendi:\n  {satir}\nLog: {LOG}   Durum: beyin takvim   Kaldır: beyin takvim kaldir")
    return 0


def cmd_kaldir(_: argparse.Namespace) -> int:
    print("takvim satırı silindi" if satiri_sil() else "kurulu takvim yok")
    return 0


def _beyin_env() -> dict[str, str]:
    env = dict(os.environ)
    p = VAULT / ".claude" / "beyin.env"
    if p.exists():
        for satir in p.read_text(encoding="utf-8").splitlines():
            satir = satir.split("#", 1)[0].strip()
            if "=" in satir:
                k, v = satir.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    env.pop("BEYIN_INVOKED_BY", None)  # derleyici bu değişkeni görürse hiç çalışmaz
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _log(mesaj: str) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M} {mesaj}\n")


def cmd_calis(a: argparse.Namespace) -> int:
    imp, diger, _ = bekleyenler()
    if not imp and not diger:
        if satiri_sil():
            _log("kuyruk boş; takvim satırı silindi")
        return 0
    env = _beyin_env()
    derleyici = os.environ.get("BEYIN_TAKVIM_DERLEYICI") or str(SCRIPT_DIR / "compile.py")  # test kancası
    komut = [sys.executable or "python3", derleyici, "--max-calls", str(a.gece)]
    cpuset = env.get("BEYIN_CPUSET", "")
    if cpuset and shutil.which("taskset"):
        komut = ["taskset", "-c", cpuset, *komut]
    t0 = dt.datetime.now()
    r = subprocess.run(komut, env=env, cwd=str(VAULT))
    imp2, diger2, son = bekleyenler()
    biten = (len(imp) + len(diger)) - (len(imp2) + len(diger2))
    _log(
        f"tur: {biten} derlendi, kalan {len(imp2)} parça + {len(diger2)} günlük, "
        f"{(dt.datetime.now() - t0).seconds // 60} dk, derleyici={son}, çıkış={r.returncode}"
    )
    if not imp2 and not diger2:
        satiri_sil()
        _log("kuyruk bitti; takvim satırı silindi")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="beyin takvim", description="Geçmiş arşivini gece takvimiyle derlet.")
    alt = ap.add_subparsers(dest="komut")
    for ad in ("durum", "kur"):
        p = alt.add_parser(ad)
        p.add_argument("--gece", type=int, default=6, help="gece başına derlenecek parça (varsayılan 6)")
        p.add_argument("--saat", default="03:00", help="SS:DD (varsayılan 03:00)")
        p.add_argument("--gunler", default="*", help="cron gün alanı: * | 1-5 | 1,3,5 | 6,0 (0=Pazar)")
    alt.add_parser("kaldir")
    p = alt.add_parser("calis")
    p.add_argument("--gece", type=int, required=True)
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0].startswith("-") and argv[0] not in ("-h", "--help"):
        argv = ["durum", *argv]
    a = ap.parse_args(argv)
    return {"durum": cmd_durum, "kur": cmd_kur, "kaldir": cmd_kaldir, "calis": cmd_calis}[a.komut](a)


if __name__ == "__main__":
    raise SystemExit(main())
