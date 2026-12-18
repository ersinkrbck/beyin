#!/usr/bin/env python3
"""Vault → yerel vektör deposu senkronu. Beyin'e özgü dosya.

2026-09-14'e kadar mem0 cloud'a gönderiyordu; artık hiçbir şey ağa çıkmaz: parçalar Ollama
(127.0.0.1) ile gömülür, `.state/vektor.npz`'de saklanır (bkz. _vektor.py).

Neyi dizinler (INCLUDE): derlenmiş kavramlar, günlük özetler (import-* hariç), Companion
ilişkisel hafıza dosyaları. Neyi dizinlemez (EXCLUDE): finans, beden, inbox, .claude, .obsidian.
Parçalar verbatim; olgu çıkarımı yok (derleyici zaten yapıyor).

Gizlilik (2026-09-18, V3'ten alınan fikir): frontmatter `visibility: private` olan dosya ya da
başlığında 🔒 olan `##`/`###` bölümü **dizinlenir** ama meta'da `visibility: private` taşır;
recall hook'u bunları hiç enjekte etmez, `beyin ara` CLI 🔒 ile gösterir (bkz. beyin_ara.py).

Durum: .state/vektor_sync.json → {"files": {yol: {"sha": …, "chunks": N}}}. Dosya sha'sı değişince
eski parçalar depodan atılır, yenileri eklenir; diskten silinen dosyanın parçaları da atılır.

Kullanım: vektor_sync.py [--dry-run] [--full] [--status]
Hook'lardan detached çağrılır (flush.py / compile.py, [BEYIN-PATCH vektor-sync]); asla hook'u kırmaz.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
from typing import Any, Iterator, Sequence

sys.dont_write_bytecode = True
import _vektor
import _portalock
import _bm25

VAULT = _vektor.VAULT_ROOT
STATE_PATH = _vektor.STATE_DIR / "vektor_sync.json"
LOCK_PATH = _vektor.STATE_DIR / "vektor_sync.lock"

# Tek yerde: bu klasörler hiçbir koşulda dizinlenmez. Genişletmek tek satır.
EXCLUDE = (
    "🔐 400-Vault",
    "💪 700-Body",
    "📥 000-Inbox",
    ".claude",
    ".obsidian",
    ".venv-mem0",
    ".git",
)
COMPANION_FILES = ("Last-Session.md", "Threads.md", "Journal.md", "Kurallar.md")
DAILY_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}\.md$")
CHUNK_MAX = 1500
CHUNK_MIN = 300  # bundan kısa bölümler öncekine birleşir
SKIP_SECTION = re.compile(r"^## (Kaynaklar|Sources)\b")
LOCK = "🔒"  # başlıkta geçerse bölüm gizli (recall enjekte etmez)


def _excluded(rel: str) -> bool:
    head = rel.split("/", 1)[0]
    return head in EXCLUDE


def iter_sources() -> Iterator[Path]:
    """Dahil edilen dosyalar, kararlı sırayla. EXCLUDE her durumda son söz sahibi."""
    candidates: list[Path] = []
    candidates += sorted((VAULT / "knowledge" / "concepts").glob("*.md"))
    candidates += sorted(p for p in (VAULT / "daily").glob("*.md") if DAILY_NAME.match(p.name))
    companion = VAULT / "🔮 850-Companion"
    candidates += [companion / name for name in COMPANION_FILES if (companion / name).exists()]
    # [BEYIN-PATCH companion-arsiv] companion_arsiv.py'nin taşıdığı eski kartlar aranabilir kalsın (2026-12-02).
    candidates += sorted((companion / "Arşiv").glob("*.md"))
    for path in candidates:
        if path.is_file() and not _excluded(_vektor.relpath(path)):
            yield path


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _frontmatter(text: str) -> tuple[str, str]:
    """(frontmatter gövdesi, kalan metin). Frontmatter yoksa ("", text)."""
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[4:end], text[end + 5 :]
    return "", text


def _strip_frontmatter(text: str) -> str:
    return _frontmatter(text)[1]


def _frontmatter_private(text: str) -> bool:
    """`visibility: private` (büyük/küçük harf, tırnak duyarsız) → dosyanın tamamı gizli."""
    header = _frontmatter(text)[0]
    match = re.search(r"(?im)^visibility:\s*[\"']?(\w+)[\"']?\s*$", header)
    return bool(match) and match.group(1).lower() == "private"


def _section_private(section: str) -> bool:
    return LOCK in section.split("\n", 1)[0]


def chunk_text(text: str, source: str) -> list[tuple[str, bool]]:
    """`##`/`###` başlık bazlı böl; uzun bölümleri paragraf sınırından ~CHUNK_MAX'a kırp.
    Her parça (metin, private) çifti: dosya frontmatter'ı `visibility: private` ise hepsi,
    başlığında 🔒 olan bölüm (ve altındaki `###` bölümleri) private.

    `###` de sınır (2026-09-14): Threads.md'de `## Closed Threads` altındaki alt başlıklar tek
    parçaya sıkışınca sinyal seyreliyordu (hedef parça 192./600 sırada); ayrılınca 1. sıra."""
    file_private = _frontmatter_private(text)
    body = _strip_frontmatter(text).strip()
    if not body:
        return []
    sections = re.split(r"(?m)^(?=##+ )", body)
    chunks: list[tuple[str, bool]] = []
    parent_private = False  # en son görülen `##` bölümünün gizliliği; `###` bunu miras alır
    for section in sections:
        section = section.strip()
        if not section or SKIP_SECTION.match(section):
            continue  # "## Kaynaklar - import-x.md" gibi bölümler aramada gürültü (ölçüldü)
        if not section.startswith("###"):
            parent_private = _section_private(section)
            private = file_private or parent_private
        else:
            private = file_private or parent_private or _section_private(section)
        if len(section) <= CHUNK_MAX:
            # Kısa bölüm (İlgili Kavramlar vb.) tek başına anlamsız; öncekine yapış (aynı gizlilikte)
            if (
                chunks
                and len(section) < CHUNK_MIN
                and chunks[-1][1] == private
                and len(chunks[-1][0]) + len(section) + 2 <= CHUNK_MAX
            ):
                chunks[-1] = (f"{chunks[-1][0]}\n\n{section}", private)
            else:
                chunks.append((section, private))
            continue
        current = ""
        for para in re.split(r"\n\s*\n", section):
            para = para.strip()
            if not para:
                continue
            if current and len(current) + len(para) + 2 > CHUNK_MAX:
                chunks.append((current, private))
                current = para
            else:
                current = f"{current}\n\n{para}" if current else para
            while len(current) > CHUNK_MAX:  # tek paragraf bile sınırı aşıyorsa sert kes
                chunks.append((current[:CHUNK_MAX], private))
                current = current[CHUNK_MAX:]
        if current:
            chunks.append((current, private))
    return [(f"[{source}]\n{c}", private) for c, private in chunks]


def load_state() -> dict[str, Any]:
    try:
        loaded = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        if isinstance(loaded, dict) and isinstance(loaded.get("files"), dict):
            return loaded
    except (OSError, ValueError):
        pass
    return {"files": {}, "updated": None}


def save_state(state: dict[str, Any]) -> None:
    state["updated"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    _vektor.STATE_DIR.mkdir(parents=True, exist_ok=True)
    temporary = STATE_PATH.with_name(f".{STATE_PATH.name}.{os.getpid()}.tmp")
    temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, STATE_PATH)


def plan(state: dict[str, Any]) -> tuple[list[tuple[Path, str, str]], list[str]]:
    """(değişen/yeni dosyalar [(path, rel, sha)], silinen rel yollar)."""
    known = state["files"]
    seen: set[str] = set()
    changed: list[tuple[Path, str, str]] = []
    for path in iter_sources():
        rel = _vektor.relpath(path)
        seen.add(rel)
        sha = _sha256(path)
        if known.get(rel, {}).get("sha") != sha:
            changed.append((path, rel, sha))
    removed = [rel for rel in known if rel not in seen]
    return changed, removed


def _drop_source(emb, meta: list[dict[str, Any]], rel: str):
    """Deponun `rel` kaynağına ait satırlarını at; (emb, meta) döner."""
    keep = [i for i, item in enumerate(meta) if item.get("source") != rel]
    if len(keep) == len(meta):
        return emb, meta
    return (emb[keep] if emb.shape[0] else emb), [meta[i] for i in keep]


def _append_chunks(emb, meta: list[dict[str, Any]], rel: str, sha: str, chunks: Sequence[tuple[str, bool]]):
    import numpy as np

    if not chunks:
        return emb, meta
    vectors = _vektor.normalize(_vektor.embed([text for text, _ in chunks]))
    for index, (chunk, private) in enumerate(chunks):
        meta.append({"source": rel, "chunk": index, "sha": sha[:12], "text": chunk,
                     "visibility": "private" if private else "internal"})
    emb = vectors if emb.shape[0] == 0 else np.vstack([emb, vectors])
    return emb, meta


def _bm25_tazele() -> int:
    """[BEYIN-PATCH bm25] İndeks depoyla tutmuyorsa yeniden kur. numpy yoksa sessizce geç."""
    try:
        emb, meta = _vektor.load_store()
        if meta and _bm25.yukle(meta) is None:
            _bm25.kur(meta)
            print(f"bm25 indeksi kuruldu: {len(meta)} parça")
    except ImportError:
        pass
    except Exception as exc:  # noqa: BLE001
        _vektor.write_health("vektor_sync", f"bm25 indeksi kurulamadı: {type(exc).__name__}: {str(exc)[:200]}")
        return 1
    return 0


def run(args: argparse.Namespace) -> int:
    state = load_state()
    if args.status:
        files = state["files"]
        total = sum(int(v.get("chunks", 0)) for v in files.values())
        private = sum(int(v.get("private", 0)) for v in files.values())
        print(f"dosya: {len(files)}  parça: {total}  private parça: {private}  güncellendi: {state.get('updated')}")
        return 0

    if args.full:
        state = {"files": {}, "updated": None}
    changed, removed = plan(state)
    planned = [chunk_text(p.read_text(encoding="utf-8"), rel) for p, rel, _ in changed]
    total_chunks = sum(len(c) for c in planned)
    total_private = sum(1 for c in planned for _, p in c if p)
    print(f"değişen/yeni: {len(changed)} dosya, {total_chunks} parça ({total_private} 🔒) · silinecek: {len(removed)} dosya")
    if args.dry_run:
        for _, rel, _ in changed:
            print(f"  + {rel}")
        for rel in removed:
            print(f"  - {rel}")
        return 0
    if not changed and not removed:
        return _bm25_tazele()  # [BEYIN-PATCH bm25] depo aynı ama indeks yok/eski olabilir

    try:
        import numpy as np  # noqa: F401 — .venv-mem0 içinde
    except ImportError:
        _vektor.write_health("vektor_sync", "numpy yok (.venv-mem0 ile çalıştır); senkron atlandı")
        print("numpy yok — .venv-mem0/bin/python ile çalıştır", file=sys.stderr)
        return 1

    started = time.monotonic()
    try:
        if args.full:
            emb, meta = _vektor.normalize([]), []
        else:
            emb, meta = _vektor.load_store()
        for rel in removed:
            emb, meta = _drop_source(emb, meta, rel)
            del state["files"][rel]
        for path, rel, sha in changed:
            chunks = chunk_text(path.read_text(encoding="utf-8"), rel)
            emb, meta = _drop_source(emb, meta, rel)
            emb, meta = _append_chunks(emb, meta, rel, sha, chunks)
            private = sum(1 for _, p in chunks if p)
            state["files"][rel] = {"sha": sha, "chunks": len(chunks), "private": private}
            print(f"  ✓ {rel} ({len(chunks)} parça" + (f", {private} 🔒" if private else "") + ")")
        # Depo ve durum birlikte yazılır; yarıda kesilirse ikisi de eski halde kalır (tutarlı)
        _vektor.save_store(emb, meta)
        save_state(state)
        _bm25.kur(meta)  # [BEYIN-PATCH bm25] aynı kilit içinde, depo sırasıyla
    except Exception as exc:  # noqa: BLE001 — Ollama kapalı / disk; hook'u kırma, sağlığa yaz
        _vektor.write_health("vektor_sync", f"senkron hatası: {type(exc).__name__}: {str(exc)[:200]}")
        print(f"HATA: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    print(f"bitti: {time.monotonic() - started:.1f} s · depo: {len(meta)} parça")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="ne dizinleneceğini göster, yazma")
    parser.add_argument("--full", action="store_true", help="depoyu sıfırdan kur")
    parser.add_argument("--status", action="store_true", help="yerel durum özeti")
    args = parser.parse_args(argv)
    os.environ["BEYIN_INVOKED_BY"] = "beyin-scripts"
    if args.status or args.dry_run:
        return run(args)
    _vektor.STATE_DIR.mkdir(parents=True, exist_ok=True)
    with LOCK_PATH.open("a+") as lock_file:
        with _portalock.exclusive(lock_file, blocking=False) as held:
            if not held:
                print("başka bir senkron çalışıyor", file=sys.stderr)
                return 0
            return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
