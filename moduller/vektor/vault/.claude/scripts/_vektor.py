#!/usr/bin/env python3
"""Yerel vektör hafıza için ortak yardımcılar (embedding, depo, arama, sağlık kaydı).

Beyin'e özgü dosya. 2026-09-14'e kadar mem0 cloud köprüsüydü (`_mem0.py`);
Kullanıcı kararıyla tamamen yerelleşti: embedding Ollama (127.0.0.1), depo `.state/vektor.npz`.
Hiçbir veri ağa çıkmaz. Ayarlar `beyin.env` üzerinden env olarak gelir:
  BEYIN_EMBED_MODEL       Ollama embedding modeli (varsayılan: nomic-embed-text)
  BEYIN_TOPK              arama sonuç sayısı (varsayılan: 3)
  BEYIN_VEKTOR_THRESHOLD  kosinüs eşiği 0-1 (varsayılan: 0.68; ölçüm 2026-09-14: alakalı ilk sonuç
                          0,70-0,86, alakasız en çok 0,67 — nomic'in taban skoru yüksek, mem0'daki 0,20 geçersiz)
  BEYIN_RECALL            1 ise prompt anında hatırlatma hook'u aktif
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from typing import Any, Sequence
import urllib.error
import urllib.request

sys.dont_write_bytecode = True

SCRIPT_DIR = Path(__file__).resolve().parent
VAULT_ROOT = SCRIPT_DIR.parent.parent
STATE_DIR = SCRIPT_DIR / ".state"
STORE_PATH = STATE_DIR / "vektor.npz"
VENV_PYTHON = VAULT_ROOT / ".venv-mem0" / "bin" / "python"  # numpy burada; klasör adı tarihsel
OLLAMA_URL = "http://127.0.0.1:11434/api/embed"
EMBED_BATCH = 64


def embed_model() -> str:
    return os.environ.get("BEYIN_EMBED_MODEL", "").strip() or "nomic-embed-text"


def top_k() -> int:
    try:
        return max(1, int(os.environ.get("BEYIN_TOPK", "3")))
    except ValueError:
        return 3


def threshold() -> float:
    try:
        return min(1.0, max(0.0, float(os.environ.get("BEYIN_VEKTOR_THRESHOLD", "0.68"))))
    except ValueError:
        return 0.68


def embed(texts: Sequence[str], timeout: float = 120.0, kind: str = "document") -> list[list[float]]:
    """Ollama /api/embed, toplu (≤EMBED_BATCH). Servis yoksa urllib.error.URLError yükselir;
    çağıran karar verir (hook: sessiz çık; sync: health'e yaz).

    kind: "document" (depoya giren parça) | "query" (arama). nomic-embed-text görev önekiyle
    eğitilmiş; öneksiz kullanım ölçüldü (2026-09-14): isabet 7/9 → önekli 9/10."""
    prefix = "search_query: " if kind == "query" else "search_document: "
    out: list[list[float]] = []
    for start in range(0, len(texts), EMBED_BATCH):
        batch = [prefix + text for text in texts[start : start + EMBED_BATCH]]
        body = json.dumps({"model": embed_model(), "input": batch}).encode("utf-8")
        request = urllib.request.Request(
            OLLAMA_URL, data=body, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
        vectors = data.get("embeddings") or []
        if len(vectors) != len(batch):
            raise RuntimeError(f"embedding sayısı uyuşmuyor: {len(vectors)} != {len(batch)}")
        out.extend(vectors)
    return out


def load_store() -> tuple[Any, list[dict[str, Any]]]:
    """(emb: float32 N×D numpy dizisi — normalize edilmiş, meta: [{source, chunk, sha, text}])."""
    import numpy as np

    if not STORE_PATH.exists():
        return np.zeros((0, 0), dtype=np.float32), []
    with np.load(STORE_PATH, allow_pickle=False) as loaded:
        emb = loaded["emb"]
        meta = json.loads(str(loaded["meta"]))
    return emb, meta


def save_store(emb: Any, meta: list[dict[str, Any]]) -> None:
    import numpy as np

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    temporary = STORE_PATH.with_name(f".{STORE_PATH.name}.{os.getpid()}.tmp.npz")
    np.savez(temporary, emb=np.asarray(emb, dtype=np.float32), meta=np.array(json.dumps(meta, ensure_ascii=False)))
    os.replace(temporary, STORE_PATH)


def normalize(vectors: Any) -> Any:
    import numpy as np

    arr = np.asarray(vectors, dtype=np.float32)
    if arr.size == 0:
        return arr
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return arr / norms


def query_scores(query: str, timeout: float = 4.0) -> tuple[Any, list[dict[str, Any]]] | None:
    """(tüm parçaların kosinüs skoru, meta). None → Ollama/depo/numpy yok ya da depo boş."""
    try:
        import numpy as np
    except ImportError:
        return None
    try:
        emb, meta = load_store()
    except (OSError, ValueError, KeyError) as exc:
        write_health("beyin_ara", f"vektör deposu okunamadı: {type(exc).__name__}: {str(exc)[:200]}")
        return None
    if emb.shape[0] == 0:
        return None  # boş depo (sync hiç çalışmamış) → kullanılamaz say, çağıran grep'e düşsün
    try:
        query_vector = normalize(embed([query[:2000]], timeout=timeout, kind="query"))[0]
    except (urllib.error.URLError, RuntimeError, TimeoutError, OSError, ValueError) as exc:
        write_health("beyin_ara", f"embedding hatası (Ollama çalışıyor mu?): {type(exc).__name__}: {str(exc)[:200]}")
        return None
    return emb @ query_vector, meta


def search(query: str, limit: int, threshold: float, timeout: float = 4.0) -> list[dict[str, Any]] | None:
    """Kosinüs araması. None → Ollama/depo/numpy yok; [] → cevap var, eşik üstü sonuç yok.
    Parça bazlı döner; kaynak başına en iyi parça seçimi ve gizlilik (visibility) süzgeci beyin_ara.py'de."""
    got = query_scores(query, timeout=timeout)
    if got is None:
        return None
    import numpy as np

    scores, meta = got
    if not meta:
        return []
    order = np.argsort(-scores)[: max(limit, 1)]
    out: list[dict[str, Any]] = []
    for index in order:
        score = float(scores[index])
        if score < threshold:
            break
        item = meta[int(index)]
        out.append({"score": score, "source": item.get("source", "?"), "text": item.get("text", ""),
                    "visibility": item.get("visibility", "internal")})  # eski depo: alan yok → internal
    return out


def write_health(component: str, error: str, warning: bool = True) -> None:
    """compile.py:write_health ile aynı dosya ve biçim; component alanı farklı."""
    try:
        payload: dict[str, Any] = {}
        health_path = STATE_DIR / "health.json"
        if health_path.exists():
            try:
                loaded = json.loads(health_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    payload.update(loaded)
            except (OSError, ValueError, json.JSONDecodeError):
                pass
        payload.update({"ts": int(time.time()), "component": component, "error": error})
        if warning:
            warnings = payload.get("warnings", [])
            if not isinstance(warnings, list):
                warnings = []
            if error not in warnings:
                warnings.append(error)
            payload["warnings"] = warnings[-20:]
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        temporary = health_path.with_name(f".{health_path.name}.{os.getpid()}.tmp")
        temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, health_path)
    except OSError:
        pass


def relpath(path: Path) -> str:
    try:
        return path.resolve().relative_to(VAULT_ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def spawn_sync() -> None:
    """[BEYIN-PATCH vektor-sync] flush/compile sonunda senkronu ayrık başlat; hiçbir hata yükseltme.

    venv yoksa hiç başlatmaz. Ollama kapalıysa sync kendi hatasını health'e yazar. Sync kendi
    kilidini tutar; aynı anda iki tetikleme gelirse ikincisi sessizce çıkar.
    """
    if not VENV_PYTHON.exists():
        return
    try:
        environment = dict(os.environ)
        environment["BEYIN_INVOKED_BY"] = "beyin-scripts"
        command = [str(VENV_PYTHON), str(SCRIPT_DIR / "vektor_sync.py")]
        cpuset = os.environ.get("BEYIN_CPUSET", "").strip()
        if cpuset and shutil.which("taskset"):
            command = ["taskset", "-c", cpuset] + command
        subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=environment,
            start_new_session=True,
        )
    except Exception:  # noqa: BLE001
        pass
