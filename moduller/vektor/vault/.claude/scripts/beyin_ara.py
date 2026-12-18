#!/usr/bin/env python3
"""`beyin ara` — vault üzerinde anlamsal arama (yerel vektör deposu, Ollama), yoksa `rg` fallback.

Kullanım:
  beyin_ara.py "<soru>" [-n 5] [--rg] [--hook]
  --rg    vektör aramayı atla, doğrudan ripgrep (v1)
  --hook  UserPromptSubmit hook modu: stdin'den hook JSON'u okur, prompt'u sorgu yapar,
          sonuç varsa `[Hafıza: beyin]` bloğunu düz metin basar (hook JSON'a sarmayı shell yapar),
          yoksa hiçbir şey basmaz. Her koşulda exit 0. Hiçbir veri ağa çıkmaz (2026-09-14'e kadar
          mem0 cloud'du).

Sonuç satırı: skor · kaynak · metin(ilk 200 kr). Bize özgü dosya.

Gizlilik (2026-09-18): meta'sı `visibility: private` olan parçalar (frontmatter ya da 🔒 başlık,
bkz. vektor_sync.py) hook modunda hiç enjekte edilmez; CLI'da varsayılan gösterilir, satır 🔒 ile
işaretlenir; `--gizli-yok` hook davranışını taklit eder.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from typing import Any, Sequence

sys.dont_write_bytecode = True
import _vektor

PREVIEW = 200
HOOK_MIN_PROMPT = 25
RG_SKIP = ("🔐 400-Vault", "💪 700-Body", ".claude", ".obsidian", ".venv-mem0", ".git")
RG_ORDER = (
    "knowledge",
    "🔮 850-Companion",
    "🧠 500-Knowledge",
    "🏰 300-Projects",
    "🛠️ 600-Arsenal",
    "🎯 100-Command-Center",
    "⚔️ 200-Goals",
    "🧘 800-Mind",
    "📦 900-Archive",
    "daily",
)


def _preview(text: str) -> str:
    text = re.sub(r"^\[[^\]]+\]\s*", "", text, count=1)  # parça başındaki [kaynak] etiketi zaten sütunda
    flat = " ".join(text.split())
    return flat[:PREVIEW] + ("…" if len(flat) > PREVIEW else "")


def search_vektor(
    query: str, limit: int, threshold: float, timeout: float, include_private: bool = True
) -> list[dict[str, Any]] | None:
    """None → vektör arama kullanılamadı (Ollama/depo/venv); [] → cevap geldi ama sonuç yok.

    Bir dosya birden çok parçayla dönebilir (başlık bazlı parçalama); kaynak başına en iyi
    parça tutulur, o yüzden depodan `limit`'in 3 katı istenir (gizliler süzülecekse 6 katı).
    Süzgeç skorlamadan sonra: skorlar değişmez, gizli parça sadece listeden düşer.
    """
    results = _vektor.search(query, limit * (3 if include_private else 6), threshold, timeout=timeout)
    if results is None:
        return None
    best: dict[str, dict[str, Any]] = {}
    for item in results:
        if not include_private and item.get("visibility") == "private":
            continue
        current = best.get(item["source"])
        if current is None or item["score"] > current["score"]:
            best[item["source"]] = item
    return sorted(best.values(), key=lambda r: -r["score"])[:limit]


# [BEYIN-PATCH bm25] Hibrit arama: vektör + BM25, reciprocal rank fusion (k=60, her listeden ilk 50
# parça). Sıralama RRF'ten gelir; enjeksiyon kapısı "kosinüs ≥ eşik YA DA bm25n ≥ BEYIN_BM25_ESIK" (bm25n: sorgunun
# ulaşılabilir en yüksek BM25 skoruna oranı, 0–1). Ölçüm ve eşik seçimi: `🛠️ 600-Arsenal/vektor.md`.
RRF_K = 60
RRF_ADAY = 50


def arama_yontemi(cli: bool = False) -> str:
    """Hook: BEYIN_ARAMA (varsayılan vektor). CLI (`beyin ara`): BEYIN_ARAMA_CLI (varsayılan hibrit; bir
    makinede ölçüldü: ilk sonucun isabeti 10→15/20, hook kapısında kazanç yok)."""
    if cli:
        return "vektor" if os.environ.get("BEYIN_ARAMA_CLI", "").strip() == "vektor" else "hibrit"
    return "hibrit" if os.environ.get("BEYIN_ARAMA", "").strip() == "hibrit" else "vektor"


def bm25_esik() -> float:
    try:
        return float(os.environ.get("BEYIN_BM25_ESIK", "0.35"))
    except ValueError:
        return 0.35


def search_hibrit(
    query: str, limit: int, threshold: float, timeout: float, include_private: bool = True,
    bm25_threshold: float | None = None,
) -> list[dict[str, Any]] | None:
    """search_vektor ile aynı sözleşme (None / [] / kaynak başına en iyi parça); sonuçlar ek olarak `bm25n` taşır.

    BM25 indeksi yoksa ya da depoyla tutmuyorsa yalnız vektör sıralamasıyla aynı sonucu verir."""
    import _bm25

    got = _vektor.query_scores(query, timeout=timeout)
    if got is None:
        return None
    cos, meta = got
    if not meta:
        return []
    import numpy as np

    xb = bm25_esik() if bm25_threshold is None else bm25_threshold
    ind = _bm25.yukle(meta)
    if ind is not None:
        bm, ust = ind.skorla(query)
        bmn = bm / ust if ust > 0 else np.zeros_like(bm)
    else:
        bmn = np.zeros_like(cos)
    rrf: dict[int, float] = {}
    for sira, i in enumerate(np.argsort(-cos)[:RRF_ADAY]):
        rrf[int(i)] = rrf.get(int(i), 0.0) + 1.0 / (RRF_K + sira + 1)
    if ind is not None:
        aday = [int(i) for i in np.argsort(-bmn)[:RRF_ADAY] if bmn[i] > 0]
        for sira, i in enumerate(aday):
            rrf[i] = rrf.get(i, 0.0) + 1.0 / (RRF_K + sira + 1)
    # Kaynak düzeyinde topla: metin RRF'te en iyi parçadan; kapı kaynağın en iyi kosinüs/bm25n değerine bakar
    # (recall_olc aynı fonksiyonu kapı 0/0 ile çağırır, böylece ölçüm ile hook aynı sayılarla çalışır).
    best: dict[str, dict[str, Any]] = {}
    for i, r in sorted(rrf.items(), key=lambda kv: -kv[1]):
        item = meta[i]
        if not include_private and item.get("visibility") == "private":
            continue
        source = item.get("source", "?")
        cur = best.get(source)
        if cur is None:
            best[source] = {"score": float(cos[i]), "bm25n": float(bmn[i]), "rrf": r, "source": source,
                            "text": item.get("text", ""), "visibility": item.get("visibility", "internal")}
        else:
            cur["score"] = max(cur["score"], float(cos[i]))
            cur["bm25n"] = max(cur["bm25n"], float(bmn[i]))
    out = [b for b in best.values() if b["score"] >= threshold or b["bm25n"] >= xb]
    return sorted(out, key=lambda b: -b["rrf"])[:limit]


def search(query: str, limit: int, threshold: float, timeout: float, include_private: bool = True,
           cli: bool = False):
    """Yöntemi arama_yontemi(cli) seçer: hook vektör, CLI hibrit (varsayılanlar; env ile değişir)."""
    if arama_yontemi(cli) == "hibrit":
        return search_hibrit(query, limit, threshold, timeout, include_private)
    return search_vektor(query, limit, threshold, timeout, include_private)


def search_rg(query: str, limit: int) -> list[dict[str, Any]]:
    """v1: metin araması. Gerçek `rg` varsa o, yoksa `grep -rIn` (bu makinede rg yok)."""
    # Sıra önemli: derlenmiş bilgi ve ilişkisel hafıza önce, ham günlükler en sonda.
    roots = [d for d in RG_ORDER if (_vektor.VAULT_ROOT / d).exists()]
    binary = shutil.which("rg")
    if binary is not None:
        command = [binary, "-i", "-n", "--no-heading", "--color=never", "-m", "3", "--sort", "path"]
        for skip in RG_SKIP:
            command += ["-g", f"!{skip}"]
        command += ["--", query, *roots]
    else:
        command = ["grep", "-rIin", "--include=*.md", "--color=never"]
        for skip in RG_SKIP:
            command += [f"--exclude-dir={skip}"]
        command += ["-e", query, *roots]
    try:
        proc = subprocess.run(
            command, capture_output=True, text=True, timeout=20, check=False, cwd=_vektor.VAULT_ROOT
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    out: list[dict[str, Any]] = []
    for line in proc.stdout.splitlines():
        path, _, rest = line.partition(":")
        lineno, _, text = rest.partition(":")
        path = path[2:] if path.startswith("./") else path
        out.append({"score": None, "source": f"{path}:{lineno}", "text": text})
        if len(out) >= limit:
            break
    return out


def format_results(results: Sequence[dict[str, Any]], mode: str) -> str:
    lines = []
    for item in results:
        score = "  rg " if item["score"] is None else f"{item['score']:.2f}".replace(".", ",")
        lock = "🔒 " if item.get("visibility") == "private" else ""
        lines.append(f"{score} · {lock}{item['source']} · {_preview(item['text'])}")
    return "\n".join(lines) if lines else f"({mode}: sonuç yok)"


# [BEYIN-PATCH karsilanmayan] Sorudaki içerik sözcüklerinden
# enjekte edilen parçaların tam metninde geçmeyenleri bildirir; ajan "konu benzer ama cevap yok" durumunu ayırır.
# Türkçe ek için 5 harf önek karşılaştırılır; ≥4 harfli, durak listesinde olmayan sözcükler sayılır.
# Satır yalnız oran ≥ 0.6 iken basılır. Ölçüm (`.claude/eval`, 0.70 eşiğinde enjeksiyon alan 31 soru): her soruda
# basınca isabetlilerin 19/23'ünde düşüyordu (gürültü); ≥0.6 kaçan+ilgisiz 6/8'i, isabetli 3/23'ü işaretler.
# Eşik aynı sette seçildi, ayrı holdout kanıtı yok.
KARSILANMAYAN_ORAN = 0.6
_DURAK = set(
    "için gibi daha neden nasıl nedir neydi neler olan olarak yine hangi hangisi hangisiydi olmalı olur şimdi "
    "bunu şunu nerede nereye nerelere zaman bana benim bizim önce sonra kadar değil acaba lazım gerek tamam "
    "yapıyorum yapmıştık yapalım ediyor oluyor çıkıyor geliyor veriyor diyor dönüyor bakalım biliyor "
    "this that what with from have does there about".split()
)


def _kucuk(metin: str) -> str:
    return metin.replace("I", "ı").replace("İ", "i").lower()


def karsilanmayan(soru: str, sonuclar: Sequence[dict[str, Any]]) -> tuple[list[str], int]:
    """(kayıtlarda geçmeyen içerik sözcükleri, toplam içerik sözcüğü)."""
    govde = _kucuk(" ".join(r.get("text", "") + " " + r.get("source", "") for r in sonuclar))
    out: list[str] = []
    gorulen: set[str] = set()
    for s in re.findall(r"[0-9A-Za-zÇĞİÖŞÜçğıöşü_.\-]+", soru):
        s = s.strip(".-_")
        k = _kucuk(s)
        if len(k) < 4 or k in _DURAK or k.isdigit() or k in gorulen:
            continue
        gorulen.add(k)
        if k[:5] not in govde:
            out.append(s)
    return out, len(gorulen)


def run_hook(limit: int, threshold: float) -> int:
    if os.environ.get("BEYIN_RECALL", "").strip() not in ("1", "true", "yes"):
        return 0
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    prompt = str(payload.get("prompt", "")).strip()
    if len(prompt) < HOOK_MIN_PROMPT or prompt.startswith("/"):
        return 0
    results = search(prompt, limit, threshold, timeout=4.0, include_private=False)
    if not results:
        return 0
    print("[Hafıza: beyin] İlgili olabilecek kayıtlar (skor · kaynak · özet):")
    print(format_results(results, "beyin"))
    eksik, toplam = karsilanmayan(prompt, results)  # [BEYIN-PATCH karsilanmayan]
    if toplam and len(eksik) / toplam >= KARSILANMAYAN_ORAN:
        print(
            f"[zayıf eşleşme: sorudaki {toplam} terimin {len(eksik)}'i bu kayıtlarda geçmiyor "
            f"({', '.join(eksik[:6])}); cevap burada olmayabilir]"
        )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("-n", type=int, default=None, help="sonuç sayısı (varsayılan BEYIN_TOPK)")
    parser.add_argument("--rg", action="store_true", help="vektör aramayı atla, ripgrep kullan")
    parser.add_argument("--threshold", type=float, default=None)
    parser.add_argument("--gizli-yok", action="store_true", help="🔒 (private) parçaları gösterme — hook davranışı")
    parser.add_argument("--hook", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    limit = args.n or _vektor.top_k()
    threshold = args.threshold if args.threshold is not None else _vektor.threshold()

    if args.hook:
        return run_hook(limit, threshold)
    if not args.query.strip():
        parser.error("sorgu boş")

    if not args.rg:
        results = search(args.query, limit, threshold, timeout=15.0, include_private=not args.gizli_yok, cli=True)
        if results is not None:
            print(format_results(results, "beyin"))
            return 0
        print("(vektör arama kullanılamadı — Ollama çalışıyor mu? → rg)", file=sys.stderr)
    print(format_results(search_rg(args.query, limit), "rg"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
