#!/usr/bin/python3
"""`bos-cekirdek` — anlık yükü ve mevcut ayırmaları görüp boş N çekirdek verir (oturumlar arası).

Kullanım:
  bos-cekirdek N [seçenekler] -- komut args…   ayırır, CEKIRDEK/CEKIRDEK_N env'ini koyar, bağlanır, exec eder
  bos-cekirdek N --pid PID [seçenekler]         listeyi basar ("26-33"), PID yaşadıkça ayırır
  bos-cekirdek N [seçenekler]                   yalnızca bakar ve basar, ayırma yapmaz
  bos-cekirdek --durum                          çekirdek başına yük ve ayırmalar

Seçenekler: --etiket X, --esik 25 (%), --sure 1.0 (sn), --tek-dugum, --bekle SN.
Çıkış: 0 tamam, 1 yetersiz çekirdek, 2 kullanım hatası (exec başarısızsa 127).

Bir çekirdek dolu sayılır, eğer:
  A  açık ayırma: /dev/shm/bos-cekirdek/<pid>.json kaydında (süreç ölünce ya da PID başka
     sürece geçince kayıt düşer; create_time ile ayırt edilir)
  Ö  örtük ayırma: kullanıcının bir süreci SINIR'ın tamamını kapsamayan bir maskeye bağlı
     (`taskset -c 26-51 …` gibi sabit aralıklı eski koşular)
  Y  ölçülen yük: `--sure` örnekte max(yük[c], yük[HT kardeşi]) > `--esik`
Seçim: önce tek NUMA düğümü (sığanlardan boşu en az olan, içinde önce bitişik blok); sığmazsa
iki düğüme yayılır ve uyarır, `--tek-dugum` ile hata döner. Ölçüm+seçim+kayıt tek flock altında.

SINIR (kullanılabilir çekirdekler): env `BOS_CEKIRDEK_SINIR`, yoksa `BEYIN_CPUSET` (ör. "0-51"), yoksa
bu sürecin affinity maskesi (kabuk `taskset`le bağlıysa o, değilse tüm çekirdekler). Bağımlılık: psutil (`python3 -m pip install --user psutil`).
Beyin'e özgü dosya.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import sys
import time
from pathlib import Path

import psutil

sys.dont_write_bytecode = True

KAYIT = Path("/dev/shm/bos-cekirdek")
BEKLE_ARALIK = 10.0


# ---------------------------------------------------------------- topoloji

def _cpulist(s: str) -> set[int]:
    out: set[int] = set()
    for parca in s.strip().split(","):
        if not parca:
            continue
        a, _, b = parca.partition("-")
        out.update(range(int(a), int(b or a) + 1))
    return out



def _sinir() -> frozenset[int]:
    """Kullanılabilir çekirdekler: BOS_CEKIRDEK_SINIR → BEYIN_CPUSET → bu sürecin affinity maskesi."""
    for ad in ("BOS_CEKIRDEK_SINIR", "BEYIN_CPUSET"):
        deger = os.environ.get(ad, "").strip()
        if deger:
            return frozenset(_cpulist(deger))
    # Kabuk `taskset` ile bağlıysa onun maskesi sınırdır; bağlı değilse tüm çekirdekler.
    return frozenset(os.sched_getaffinity(0))


SINIR = _sinir()


def sikistir(cpus) -> str:
    c = sorted(cpus)
    if not c:
        return "-"
    out, bas, son = [], c[0], c[0]
    for x in c[1:]:
        if x == son + 1:
            son = x
            continue
        out.append(f"{bas}-{son}" if son > bas else f"{bas}")
        bas = son = x
    out.append(f"{bas}-{son}" if son > bas else f"{bas}")
    return ",".join(out)


def dugumler() -> dict[int, list[int]]:
    d: dict[int, list[int]] = {}
    for p in sorted(Path("/sys/devices/system/node").glob("node[0-9]*")):
        cpus = _cpulist((p / "cpulist").read_text()) & SINIR
        if cpus:
            d[int(p.name[4:])] = sorted(cpus)
    return d or {0: sorted(SINIR)}


def kardesler() -> dict[int, set[int]]:
    out: dict[int, set[int]] = {}
    for c in SINIR:
        f = Path(f"/sys/devices/system/cpu/cpu{c}/topology/thread_siblings_list")
        try:
            out[c] = _cpulist(f.read_text())
        except OSError:
            out[c] = {c}
    return out


# ---------------------------------------------------------------- ayırmalar

def _yasiyor(pid: int, ct: float) -> bool:
    try:
        return abs(psutil.Process(pid).create_time() - ct) < 0.5
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False


def acik_ayirmalar() -> list[dict]:
    """Geçerli kayıtları döndürür, ölü olanları siler (kilit altında çağrılır)."""
    out = []
    for f in KAYIT.glob("*.json"):
        try:
            r = json.loads(f.read_text())
        except (OSError, ValueError):
            f.unlink(missing_ok=True)
            continue
        if _yasiyor(r.get("pid", -1), r.get("create_time", -1)):
            out.append(r)
        else:
            f.unlink(missing_ok=True)
    return out


def ortuk_ayirmalar(haric: set[int]) -> list[dict]:
    """Maskesi SINIR'ı tam kapsamayan süreçler, maske başına gruplanmış."""
    uid = os.getuid()
    gruplar: dict[frozenset, list[psutil.Process]] = {}
    for p in psutil.process_iter(["pid", "uids"]):
        try:
            if p.info["uids"] is None or p.info["uids"].real != uid or p.pid in haric:
                continue
            maske = frozenset(p.cpu_affinity())
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
        if SINIR <= maske:
            continue
        s = maske & SINIR
        if s:
            gruplar.setdefault(frozenset(s), []).append(p)
    out = []
    for s, procs in gruplar.items():
        pidler = {p.pid for p in procs}
        bas = []
        for p in procs:
            try:
                if p.ppid() not in pidler:
                    bas.append(p)
            except psutil.NoSuchProcess:
                pass
        temsil = (bas or procs)[0]
        try:
            komut = " ".join(temsil.cmdline())[:70] or temsil.name()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            komut = "?"
        out.append({"cpus": sorted(s), "pidler": sorted(pidler), "pid": temsil.pid, "komut": komut})
    return out


def atalar() -> set[int]:
    out = {os.getpid()}
    try:
        for p in psutil.Process().parents():
            out.add(p.pid)
    except psutil.Error:
        pass
    return out


# ---------------------------------------------------------------- ölçüm ve seçim

def durum_olc(sure: float, esik: float) -> dict:
    acik = acik_ayirmalar()
    acik_pid = {r["pid"] for r in acik}
    ortuk = [g for g in ortuk_ayirmalar(atalar()) if not (set(g["pidler"]) & acik_pid)]
    yuk = psutil.cpu_percent(interval=sure, percpu=True)
    kar = kardesler()
    fiz = {c: max(yuk[k] for k in kar[c] if k < len(yuk)) for c in SINIR}
    dolu: dict[int, str] = {}
    for c in SINIR:
        if fiz[c] > esik:
            dolu[c] = "Y"
    for g in ortuk:
        for c in g["cpus"]:
            dolu[c] = "Ö"
    for r in acik:
        for c in r["cpus"]:
            dolu[c] = "A"
    return {"acik": acik, "ortuk": ortuk, "yuk": fiz, "dolu": dolu}


def _bitisik_bloklar(cpus: list[int]) -> list[list[int]]:
    bloklar: list[list[int]] = []
    for c in sorted(cpus):
        if bloklar and c == bloklar[-1][-1] + 1:
            bloklar[-1].append(c)
        else:
            bloklar.append([c])
    return bloklar


def _dugumden_al(bos: list[int], n: int) -> list[int]:
    uyan = [b for b in _bitisik_bloklar(bos) if len(b) >= n]
    if uyan:
        return min(uyan, key=len)[:n]     # en küçük yeterli blok, büyük blok büyük işe kalsın
    return sorted(bos)[:n]


def sec(n: int, dolu: dict[int, str], tek_dugum: bool) -> tuple[list[int] | None, str]:
    dug = dugumler()
    bos = {d: [c for c in cs if c not in dolu] for d, cs in dug.items()}
    sigan = [d for d in bos if len(bos[d]) >= n]
    if sigan:
        d = min(sigan, key=lambda d: (len(bos[d]), d))
        return _dugumden_al(bos[d], n), ""
    toplam = sum(len(v) for v in bos.values())
    dagilim = ", ".join(f"node{d} {len(v)}" for d, v in bos.items())
    if tek_dugum or toplam < n:
        neden = "tek düğüme sığmıyor" if toplam >= n else "yetersiz"
        return None, f"istenen {n}, boş {toplam} ({dagilim}): {neden}"
    secim: list[int] = []
    for d in sorted(bos, key=lambda d: -len(bos[d])):
        al = _dugumden_al(bos[d], min(n - len(secim), len(bos[d])))
        secim.extend(al)
        if len(secim) >= n:
            break
    return sorted(secim), f"uyarı: {n} çekirdek tek NUMA düğümüne sığmadı ({dagilim}), iki düğüme yayıldı"


# ---------------------------------------------------------------- komutlar

class Kilit:
    def __enter__(self):
        KAYIT.mkdir(mode=0o755, exist_ok=True)
        self.f = open(KAYIT / ".kilit", "w")
        fcntl.flock(self.f, fcntl.LOCK_EX)
        return self

    def __exit__(self, *a):
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def kayit_yaz(pid: int, cpus: list[int], etiket: str) -> None:
    r = {"pid": pid, "create_time": psutil.Process(pid).create_time(), "cpus": cpus,
         "etiket": etiket, "zaman": time.time()}
    tmp = KAYIT / f".{pid}.tmp"
    tmp.write_text(json.dumps(r))
    os.replace(tmp, KAYIT / f"{pid}.json")


def _yas(sn: float) -> str:
    sn = int(sn)
    return f"{sn // 3600}s{sn % 3600 // 60:02d}d" if sn >= 3600 else f"{sn // 60}d{sn % 60:02d}s"


def durum_bas(sure: float, esik: float) -> int:
    with Kilit():
        d = durum_olc(sure, esik)
    print(f"Çekirdek durumu ({sure:g} sn örnek, eşik %{esik:g}) — · boş, A açık ayırma, Ö örtük ayırma, Y yük")
    for dn, cs in dugumler().items():
        bos = sum(1 for c in cs if c not in d["dolu"])
        print(f"\nnode{dn} {sikistir(cs)}  boş {bos}/{len(cs)}")
        print("  çek " + " ".join(f"{c:>3}" for c in cs))
        print("  dur " + " ".join(f"{d['dolu'].get(c, '·'):>3}" for c in cs))
        print("  yük " + " ".join(f"{d['yuk'][c]:>3.0f}" for c in cs))
    simdi = time.time()
    if d["acik"]:
        print("\nAçık ayırmalar:")
        for r in sorted(d["acik"], key=lambda r: r["cpus"]):
            try:
                komut = " ".join(psutil.Process(r["pid"]).cmdline())[:60]
            except psutil.Error:
                komut = "?"
            print(f"  {sikistir(r['cpus']):<12} pid {r['pid']:<8} {_yas(simdi - r['zaman']):>7}  "
                  f"[{r.get('etiket') or '-'}] {komut}")
    if d["ortuk"]:
        print("\nÖrtük ayırmalar (taskset ile bağlı, kayıtsız):")
        for g in sorted(d["ortuk"], key=lambda g: g["cpus"]):
            print(f"  {sikistir(g['cpus']):<12} pid {g['pid']:<8} {len(g['pidler']):>3} süreç  {g['komut']}")
    return 0


def ayir(a: argparse.Namespace, komut: list[str]) -> int:
    son = time.monotonic() + (a.bekle or 0)
    while True:
        with Kilit():
            d = durum_olc(a.sure, a.esik)
            secim, mesaj = sec(a.n, d["dolu"], a.tek_dugum)
            if secim is not None:
                if komut:
                    kayit_yaz(os.getpid(), secim, a.etiket or os.path.basename(komut[0]))
                elif a.pid:
                    kayit_yaz(a.pid, secim, a.etiket)
                break
        if time.monotonic() + BEKLE_ARALIK > son:
            print(f"bos-cekirdek: {mesaj}", file=sys.stderr)
            return 1
        time.sleep(BEKLE_ARALIK)
    if mesaj:
        print(f"bos-cekirdek: {mesaj}", file=sys.stderr)
    liste = sikistir(secim)
    if not komut:
        print(liste)
        if not a.pid:
            print("bos-cekirdek: --pid verilmedi, ayırma yapılmadı (yalnızca bakıldı)", file=sys.stderr)
        return 0
    os.sched_setaffinity(0, secim)
    os.environ["CEKIRDEK"] = liste
    os.environ["CEKIRDEK_N"] = str(len(secim))
    try:
        os.execvp(komut[0], komut)
    except OSError as e:
        (KAYIT / f"{os.getpid()}.json").unlink(missing_ok=True)
        print(f"bos-cekirdek: {komut[0]}: {e.strerror}", file=sys.stderr)
        return 127


def main(argv: list[str]) -> int:
    komut: list[str] = []
    if "--" in argv:
        i = argv.index("--")
        argv, komut = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(prog="bos-cekirdek", description="Boş N çekirdek ayırır (oturumlar arası).")
    ap.add_argument("n", nargs="?", type=int, help="istenen çekirdek sayısı")
    ap.add_argument("--durum", action="store_true", help="çekirdek başına yük ve ayırmalar")
    ap.add_argument("--pid", type=int, help="ayırmayı bu PID'e bağla (komutsuz kullanımda)")
    ap.add_argument("--etiket", default="", help="ayırma etiketi (--durum'da görünür)")
    ap.add_argument("--esik", type=float, default=25.0, help="bu yüzdeden yüklü çekirdek dolu sayılır")
    ap.add_argument("--sure", type=float, default=1.0, help="yük ölçüm süresi (sn)")
    ap.add_argument("--tek-dugum", action="store_true", help="tek NUMA düğümüne sığmazsa hata ver")
    ap.add_argument("--bekle", type=float, default=0.0, help="yetersizse bu kadar sn yeniden dene")
    a = ap.parse_args(argv)
    if a.durum:
        return durum_bas(a.sure, a.esik)
    if a.n is None or not 1 <= a.n <= len(SINIR):
        ap.print_usage(sys.stderr)
        print(f"bos-cekirdek: N 1-{len(SINIR)} arası olmalı", file=sys.stderr)
        return 2
    if a.pid is not None and komut:
        print("bos-cekirdek: --pid ile '-- komut' birlikte verilmez", file=sys.stderr)
        return 2
    if a.pid is not None and not psutil.pid_exists(a.pid):
        print(f"bos-cekirdek: pid {a.pid} yok", file=sys.stderr)
        return 2
    return ayir(a, komut)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
