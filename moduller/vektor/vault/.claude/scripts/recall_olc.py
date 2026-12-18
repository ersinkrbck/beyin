#!/usr/bin/env python3
"""Recall ölçümü: donmuş soru setiyle (`.claude/eval/recall.jsonl`) vektör aramanın isabetini ve eşiğini ölçer.

Dev/holdout kapısı fikriyle hatırlatma eşiğini ölçer. Beyin'e özgü dosya. Hook ile
aynı yolu kullanır: `beyin_ara.search_vektor(include_private=False)`, kaynak başına en iyi parça.

Kullanım (venv şart, Ollama açık olmalı):
  .venv-mem0/bin/python .claude/scripts/recall_olc.py [--set .claude/eval/recall.jsonl] [--topk 3]

Ölçütler:
  isabet          : beklenen kavram notu, adını taşıyan connection notu ya da `sources:` daily dosyası
  ilgili sorular  : hit@1, hit@3, MRR@10, beklenen kaynağın skoru
  eşik taraması   : her eşikte "doğru enjeksiyon" (beklenen ilk topk'da ve skor ≥ eşik) oranı,
                    ilgisiz sorularda "yanlış enjeksiyon" (ilk sonuç ≥ eşik) oranı,
                    ilgili sorularda enjekte edilen gürültü (≥ eşik, beklenmeyen) ortalaması
Eşik dev setinde seçilir, holdout'ta raporlanır. Sonuç düz metin; Ollama yoksa çıkış 2.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vektor  # noqa: E402
import beyin_ara  # noqa: E402

VARSAYILAN_SET = _vektor.VAULT_ROOT / ".claude" / "eval" / "recall.jsonl"
ESIKLER = [round(0.60 + 0.02 * i, 2) for i in range(11)]


def _kaynak_daily(kavram: str) -> list[str]:
    """Kavram notunun frontmatter `sources: [YYYY-MM-DD.md, …]` alanındaki daily dosyaları."""
    try:
        metin = (_vektor.VAULT_ROOT / kavram).read_text(encoding="utf-8")
    except OSError:
        return []
    for satir in metin.split("\n---", 1)[0].splitlines():
        if satir.startswith("sources:"):
            return ["daily/" + x.strip(" []'\"") for x in satir[8:].split(",") if x.strip(" []'\"")]
    return []


def _isabet(kaynak: str, beklenen: list[str]) -> bool:
    """İsabet: beklenen kavram notu, adını taşıyan connection notu ya da kavramın derlendiği daily dosyası."""
    for b in beklenen:
        if kaynak == b:
            return True
        slug = Path(b).stem
        if kaynak.startswith("knowledge/connections/") and slug in kaynak:
            return True
        if kaynak in _KAYNAK_DAILY.setdefault(b, _kaynak_daily(b)):
            return True
    return False


_KAYNAK_DAILY: dict[str, list[str]] = {}


def olc(soru_seti: list[dict], topk: int, yontem: str = "vektor") -> list[dict]:
    satirlar = []
    for s in soru_seti:
        if yontem == "hibrit":  # [BEYIN-PATCH bm25] kapı kapalı (0/0): saf RRF sıralaması, kapı taramada uygulanır
            sonuc = beyin_ara.search_hibrit(s["soru"], 10, 0.0, timeout=30.0, include_private=False, bm25_threshold=0.0)
        else:
            sonuc = beyin_ara.search_vektor(s["soru"], 10, 0.0, timeout=30.0, include_private=False)
        if sonuc is None:
            print("vektör arama kullanılamadı (Ollama/depo/venv)", file=sys.stderr)
            sys.exit(2)
        sira = next((i + 1 for i, r in enumerate(sonuc) if _isabet(r["source"], s["beklenen"])), None)
        satirlar.append({
            **s,
            "sira": sira,
            "skorlar": [round(r["score"], 4) for r in sonuc[:topk]],
            "bm25n": [round(r.get("bm25n", 0.0), 4) for r in sonuc[:topk]],
            "kaynaklar": [r["source"] for r in sonuc[:topk]],
            "hedef_skor": round(sonuc[sira - 1]["score"], 4) if sira else None,
            "hedef_bm25n": round(sonuc[sira - 1].get("bm25n", 0.0), 4) if sira else None,
            "ilk_skor": round(sonuc[0]["score"], 4) if sonuc else 0.0,
        })
    return satirlar


def ozet(satirlar: list[dict], kume: str, topk: int) -> list[str]:
    ilgili = [r for r in satirlar if r["kume"] == kume]
    if not ilgili:
        return []
    n = len(ilgili)
    h1 = sum(1 for r in ilgili if r["sira"] == 1)
    h3 = sum(1 for r in ilgili if r["sira"] and r["sira"] <= topk)
    mrr = sum(1 / r["sira"] for r in ilgili if r["sira"]) / n
    return [f"{kume:8} n={n:2}  hit@1={h1}/{n}  hit@{topk}={h3}/{n}  MRR@10={mrr:.3f}"]


def _gecer(skor: float, bmn: float, e: float, xb: float) -> bool:
    """Hook kapısı: kosinüs ≥ eşik ya da bm25n ≥ xb (xb > 1 → BM25 kapısı kapalı = yalnız vektör kapısı)."""
    return skor >= e or bmn >= xb


def tarama(satirlar: list[dict], kume: str, topk: int, xb: float = 9.0) -> list[str]:
    ilgili = [r for r in satirlar if r["kume"] == kume]
    ilgisiz = [r for r in satirlar if r["kume"] == "ilgisiz"]
    out = [f"eşik  doğru-enj({kume})  gürültü/soru  yanlış-enj(ilgisiz)" + (f"   [bm25n ≥ {xb:.2f}]" if xb <= 1 else "")]
    for e in ESIKLER:
        dogru = sum(1 for r in ilgili if r["sira"] and r["sira"] <= topk and _gecer(r["hedef_skor"], r["hedef_bm25n"] or 0, e, xb))
        gurultu = sum(
            sum(1 for sk, bn, kay in zip(r["skorlar"], r["bm25n"], r["kaynaklar"])
                if _gecer(sk, bn, e, xb) and not _isabet(kay, r["beklenen"]))
            for r in ilgili
        ) / max(len(ilgili), 1)
        yanlis = sum(1 for r in ilgisiz if any(_gecer(sk, bn, e, xb) for sk, bn in zip(r["skorlar"], r["bm25n"])))
        out.append(f"{e:.2f}  {dogru:3}/{len(ilgili):<3}         {gurultu:5.2f}        {yanlis:3}/{len(ilgisiz)}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", default=str(VARSAYILAN_SET))
    ap.add_argument("--topk", type=int, default=_vektor.top_k())
    ap.add_argument("--json", help="satır bazlı ham sonucu bu dosyaya yaz")
    ap.add_argument("--yontem", choices=("vektor", "hibrit"), default="vektor")
    ap.add_argument("--bm25-esik", type=float, nargs="*", default=[], help="hibritte taranacak bm25n kapı eşikleri")
    a = ap.parse_args()
    soru_seti = [json.loads(x) for x in Path(a.set).read_text(encoding="utf-8").splitlines() if x.strip()]
    satirlar = olc(soru_seti, a.topk, a.yontem)
    import datetime as _dt
    _, _meta = _vektor.load_store()
    print(f"model={_vektor.embed_model()}  yöntem={a.yontem}  topk={a.topk}  mevcut eşik={_vektor.threshold()}  "
          f"soru={len(satirlar)}  depo={len(_meta)} parça  tarih={_dt.datetime.now():%Y-%m-%d %H:%M}")
    if a.yontem == "hibrit":
        import _bm25
        print(f"bm25: k1={_bm25.K1} b={_bm25.B} önek={_bm25.ONEK}  rrf k={beyin_ara.RRF_K} aday={beyin_ara.RRF_ADAY}")
    for k in ("dev", "holdout", "terim"):
        print("\n".join(ozet(satirlar, k, a.topk)))
    isk = [r["ilk_skor"] for r in satirlar if r["kume"] == "ilgisiz"]
    hed = sorted(r["hedef_skor"] for r in satirlar if r["kume"] != "ilgisiz" and r["hedef_skor"])
    print(f"ilgisiz ilk skor: en çok {max(isk):.3f}, ort {sum(isk)/len(isk):.3f}")
    print(f"beklenen kaynağın skoru: en az {hed[0]:.3f}, medyan {hed[len(hed)//2]:.3f}")
    for k in ("dev", "holdout", "terim"):
        if not any(r["kume"] == k for r in satirlar):
            continue
        print()
        print("\n".join(tarama(satirlar, k, a.topk)))
        for xb in a.bm25_esik:
            print("\n".join(tarama(satirlar, k, a.topk, xb)))
    kacan = [r for r in satirlar if r["kume"] != "ilgisiz" and not (r["sira"] and r["sira"] <= a.topk)]
    if kacan:
        print("\nilk topk'da bulunamayan:")
        for r in kacan:
            print(f"  [{r['kume']}] sıra={r['sira']}  {r['soru'][:70]}  → ilk: {r['kaynaklar'][0] if r['kaynaklar'] else '-'}")
    if a.json:
        Path(a.json).write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in satirlar) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    os.environ.setdefault("BEYIN_INVOKED_BY", "recall_olc")
    sys.exit(main())
