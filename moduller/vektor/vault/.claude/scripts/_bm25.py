#!/usr/bin/env python3
"""BM25 sözcük indeksi: vektör deposunun (`.state/vektor.npz`) parçaları üzerinde, aynı sırayla.

Beyin'e özgü dosya [BEYIN-PATCH bm25]. Gerekçe: vektör arama birebir terimleri (kimlik, dosya adı, araç adı)
kaçırabiliyor; Anthropic "Contextual Retrieval" ölçümünde embedding'e BM25 eklemek top-20 kaçırmayı
%35 yerine %49 düşürüyor. Bu sistemdeki etkisi ölçüldü, bkz. `🛠️ 600-Arsenal/vektor.md`.

Tokenizer: Türkçe küçük harf (I→ı, İ→i), harf/rakam dizileri; alfabetik sözcükler 5 harf önekle kesilir (Türkçe
ek: "parçacığıyla" → "parça"; beyin_ara.karsilanmayan ile aynı mantık), rakam içeren sözcükler tam kalır.
İndeks `.state/bm25.npz`: CSR postings (terim → parça, tf), parça uzunlukları, depo parmak izi. Parmak izi
vektör deposununkiyle tutmazsa arama BM25'siz (yalnız vektör) devam eder; senkron indeksi yeniden kurar.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from typing import Any, Sequence

import _vektor

INDEX_PATH = _vektor.STATE_DIR / "bm25.npz"
K1 = 1.2
B = 0.75
ONEK = 5
_SOZCUK = re.compile(r"[0-9a-zçğıöşüâîû_]+")
DURAK = set(
    "ve ile bir bu şu o da de mi mı mu mü ki ama için gibi daha çok en ne neden nasıl nedir olan olarak "
    "var yok her hem ya veya değil kadar sonra önce şimdi bunu şunu bana beni benim bizim sen sana "
    "the a an and or of to in on for is are was be with this that it as at by from".split()
)


def _kucuk(metin: str) -> str:
    return metin.replace("I", "ı").replace("İ", "i").lower()


def tokenize(metin: str) -> list[str]:
    out: list[str] = []
    for s in _SOZCUK.findall(_kucuk(metin)):
        s = s.strip("_")
        if len(s) < 2 or s in DURAK:
            continue
        if not any(c.isdigit() for c in s):
            s = s[:ONEK]
        out.append(s)
    return out


def parmak_izi(meta: Sequence[dict[str, Any]]) -> str:
    h = hashlib.sha256()
    for m in meta:
        h.update(f"{m.get('source')}|{m.get('chunk')}|{m.get('sha')}\n".encode("utf-8"))
    return h.hexdigest()[:16]


def kur(meta: Sequence[dict[str, Any]]) -> None:
    """Depo meta'sından indeksi kur ve atomik yaz."""
    import numpy as np

    sozluk: dict[str, int] = {}
    satir: list[list[tuple[int, int]]] = []
    uzunluk = np.zeros(len(meta), dtype=np.float32)
    for d, m in enumerate(meta):
        tf: dict[int, int] = {}
        tokenler = tokenize(m.get("text", ""))
        uzunluk[d] = len(tokenler)
        for t in tokenler:
            i = sozluk.setdefault(t, len(sozluk))
            if i == len(satir):
                satir.append([])
            tf[i] = tf.get(i, 0) + 1
        for i, n in tf.items():
            satir[i].append((d, n))
    indptr = np.zeros(len(satir) + 1, dtype=np.int64)
    for i, s in enumerate(satir):
        indptr[i + 1] = indptr[i] + len(s)
    doc = np.fromiter((d for s in satir for d, _ in s), dtype=np.int32, count=int(indptr[-1]))
    tfs = np.fromiter((n for s in satir for _, n in s), dtype=np.float32, count=int(indptr[-1]))
    _vektor.STATE_DIR.mkdir(parents=True, exist_ok=True)
    gecici = INDEX_PATH.with_name(f".{INDEX_PATH.name}.{os.getpid()}.tmp.npz")
    np.savez(
        gecici,
        indptr=indptr,
        doc=doc,
        tf=tfs,
        dl=uzunluk,
        sozluk=np.array(json.dumps(list(sozluk), ensure_ascii=False)),
        iz=np.array(parmak_izi(meta)),
    )
    os.replace(gecici, INDEX_PATH)


class Indeks:
    def __init__(self) -> None:
        import numpy as np

        with np.load(INDEX_PATH, allow_pickle=False) as y:
            self.indptr = y["indptr"]
            self.doc = y["doc"]
            self.tf = y["tf"]
            self.dl = y["dl"]
            self.iz = str(y["iz"])
            self.sozluk = {t: i for i, t in enumerate(json.loads(str(y["sozluk"])))}
        self.n = len(self.dl)
        self.avgdl = float(self.dl.mean()) if self.n else 1.0

    def skorla(self, sorgu: str) -> tuple[Any, float]:
        """(N boyutlu BM25 skoru, sorgunun ulaşılabilir en yüksek skoru ≈ Σ idf·(k1+1)).

        İkinci değer normalize skor (bm25n = skor / üst sınır, 0–1) içindir: uzun sorguda mutlak skor büyür,
        kapı eşiği sorgu uzunluğundan bağımsız kalsın diye oran kullanılır."""
        import numpy as np

        skor = np.zeros(self.n, dtype=np.float32)
        ust = 0.0
        for t in set(tokenize(sorgu)):
            i = self.sozluk.get(t)
            if i is None:
                continue
            a, b = int(self.indptr[i]), int(self.indptr[i + 1])
            df = b - a
            idf = float(np.log(1.0 + (self.n - df + 0.5) / (df + 0.5)))
            d = self.doc[a:b]
            tf = self.tf[a:b]
            skor[d] += idf * tf * (K1 + 1) / (tf + K1 * (1 - B + B * self.dl[d] / self.avgdl))
            ust += idf * (K1 + 1)
        return skor, ust


def yukle(meta: Sequence[dict[str, Any]]) -> Indeks | None:
    """İndeks yoksa ya da depoyla tutmuyorsa None (çağıran yalnız vektöre düşer)."""
    if not INDEX_PATH.exists():
        return None
    try:
        ind = Indeks()
    except (OSError, ValueError, KeyError) as exc:
        _vektor.write_health("bm25", f"indeks okunamadı: {type(exc).__name__}: {str(exc)[:200]}")
        return None
    if ind.n != len(meta) or ind.iz != parmak_izi(meta):
        return None
    return ind
