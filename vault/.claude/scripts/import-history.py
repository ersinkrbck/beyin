#!/usr/bin/env python3
"""import-history.py — yerel YZ CLI sohbet geçmişlerini vault'un günlük log biçimine çevirir.

Kaynaklar (adaptörler): claude-code, gemini-cli, antigravity, codex, copilot
Çıktı: daily/import-<kaynak>-YYYY-MM-part-NNN.md  (gecmis-import biçimi; compile.py aynı yoldan işler)

Kullanım:
  python3 import-history.py --preview --source claude-code      # sayım, yazmaz
  python3 import-history.py --write   --source claude-code      # yazar (mevcut part dosyalarını atlar)
  python3 import-history.py --preview --source all
Seçenekler: --min-turns N (vars. 2) --since YYYY-MM-DD --turn-cap N (vars. 3000 kr) --part-chars N (vars. 150000)

Yalnızca kullanıcı/asistan METİN blokları alınır; araç çağrıları/sonuçları, düşünce blokları,
sistem/geliştirici mesajları ve alt-ajan transcript'leri atlanır. Hiçbir şey dışarı gönderilmez.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sqlite3
import sys
from pathlib import Path
from typing import Iterator

HOME = Path.home()
VAULT = Path(__file__).resolve().parent.parent.parent
DAILY = VAULT / "daily"

SOURCES = ("claude-code", "gemini-cli", "antigravity", "codex", "copilot")

# ----------------------------------------------------------------------------- yardımcılar

def _short_home(p: str) -> str:
    h = str(HOME)
    return "~" + p[len(h):] if p.startswith(h) else p


def _parse_ts(value) -> dt.datetime | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        if value > 1e12:
            value = value / 1000
        return dt.datetime.fromtimestamp(value, tz=dt.timezone.utc)
    if isinstance(value, str):
        v = value.strip().replace("Z", "+00:00")
        try:
            d = dt.datetime.fromisoformat(v)
        except ValueError:
            return None
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.astimezone(dt.timezone.utc)
    return None


def _clean(text: str, cap: int) -> str:
    text = text.replace("\r", "").strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    if len(text) > cap:
        text = text[:cap].rstrip() + f" …[{len(text) - cap} kr kırpıldı]"
    return text


class Session:
    __slots__ = ("source", "sid", "title", "cwd", "start", "turns", "path")

    def __init__(self, source: str, sid: str, path: str):
        self.source = source
        self.sid = sid
        self.title = ""
        self.cwd = ""
        self.start: dt.datetime | None = None
        self.turns: list[tuple[str, str]] = []
        self.path = path

    def add(self, role: str, text: str, ts=None):
        text = (text or "").strip()
        if not text:
            return
        if self.start is None:
            self.start = _parse_ts(ts)
        # ardışık aynı rol -> birleştir (akış parçaları)
        if self.turns and self.turns[-1][0] == role:
            self.turns[-1] = (role, self.turns[-1][1] + "\n" + text)
        else:
            self.turns.append((role, text))

    @property
    def chars(self) -> int:
        return sum(len(t) for _, t in self.turns)


# ----------------------------------------------------------------------------- adaptörler

def _text_blocks(content) -> str:
    """Claude/Codex tarzı content: str | [ {type:text,text} | {text} | ... ]"""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        out = []
        for b in content:
            if not isinstance(b, dict):
                continue
            t = b.get("type")
            if t in (None, "text", "input_text", "output_text") and isinstance(b.get("text"), str):
                out.append(b["text"])
        return "\n".join(out)
    return ""


INJECTED = re.compile(r"^\s*(<(environment_context|user_instructions|system-reminder|command-name|local-command)|# AGENTS\.md)")


def src_claude_code() -> Iterator[Session]:
    root = HOME / ".claude" / "projects"
    for proj in sorted(root.iterdir()):
        if not proj.is_dir():
            continue
        for f in sorted(proj.glob("*.jsonl")):  # alt dizinler (alt ajan/tool-results) alınmaz
            s = Session("claude-code", f.stem, str(f))
            try:
                with f.open(encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        try:
                            d = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        t = d.get("type")
                        if t == "ai-title" and not s.title:
                            s.title = str(d.get("aiTitle") or "")
                        if t not in ("user", "assistant") or d.get("isMeta"):
                            continue
                        if d.get("isSidechain"):
                            continue
                        if not s.cwd and d.get("cwd"):
                            s.cwd = d["cwd"]
                        m = d.get("message") or {}
                        c = m.get("content")
                        if t == "user" and isinstance(c, list) and c and all(
                            isinstance(b, dict) and b.get("type") == "tool_result" for b in c
                        ):
                            continue
                        text = _text_blocks(c)
                        if t == "user" and INJECTED.match(text):
                            continue
                        s.add(t, text, d.get("timestamp"))
            except OSError:
                continue
            if s.turns:
                if not s.title:
                    s.title = s.turns[0][1][:80].replace("\n", " ")
                yield s


def src_gemini_cli() -> Iterator[Session]:
    root = HOME / ".gemini" / "tmp"
    if not root.is_dir():
        return
    for proj in sorted(root.iterdir()):
        chats = proj / "chats"
        if not chats.is_dir():
            continue
        cwd = ""
        pr = proj / ".project_root"
        if pr.is_file():
            cwd = pr.read_text(encoding="utf-8", errors="replace").strip()
        for f in sorted(chats.glob("session-*.json*")):
            s = Session("gemini-cli", f.stem, str(f))
            s.cwd = cwd
            if f.suffix == ".json":
                try:
                    d = json.loads(f.read_text(encoding="utf-8", errors="replace"))
                except (json.JSONDecodeError, OSError):
                    continue
                s.start = _parse_ts(d.get("startTime"))
                for m in d.get("messages") or []:
                    role = "user" if m.get("type") == "user" else "assistant"
                    if m.get("type") not in ("user", "gemini"):
                        continue
                    s.add(role, _gemini_content(m.get("content")), m.get("timestamp"))
            else:
                order: list[str] = []
                latest: dict[str, dict] = {}
                try:
                    with f.open(encoding="utf-8", errors="replace") as fh:
                        for line in fh:
                            try:
                                d = json.loads(line)
                            except json.JSONDecodeError:
                                continue
                            if "$set" in d:
                                continue
                            if "sessionId" in d and "type" not in d:
                                s.start = _parse_ts(d.get("startTime"))
                                continue
                            if d.get("type") not in ("user", "gemini"):
                                continue
                            mid = str(d.get("id") or len(order))
                            if mid not in latest:
                                order.append(mid)
                            latest[mid] = d  # akışta son hali geçerli
                except OSError:
                    continue
                for mid in order:
                    d = latest[mid]
                    role = "user" if d.get("type") == "user" else "assistant"
                    s.add(role, _gemini_content(d.get("content")), d.get("timestamp"))
            if s.turns:
                s.title = s.turns[0][1][:80].replace("\n", " ")
                yield s


def _gemini_content(c) -> str:
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and isinstance(b.get("text"), str))
    return ""


_AGY_META = re.compile(r"<ADDITIONAL_METADATA>.*?</ADDITIONAL_METADATA>", re.S)
_AGY_WRAP = re.compile(r"</?USER_REQUEST>")


def _agy_user(text: str) -> str:
    """Antigravity kullanıcı girdisindeki sarmal etiketleri ve zaman/ortam meta bloğunu at."""
    text = _AGY_META.sub("", text)
    return _AGY_WRAP.sub("", text).strip()


def src_antigravity() -> Iterator[Session]:
    root = HOME / ".gemini" / "antigravity-cli"
    brain = root / "brain"
    if not brain.is_dir():
        return
    titles: dict[str, tuple[str, str]] = {}
    db = root / "conversation_summaries.db"
    if db.is_file():
        try:
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            for cid, title, ws in con.execute("select conversation_id, title, workspace_uris from conversation_summaries"):
                titles[str(cid)] = (str(title or ""), str(ws or ""))
            con.close()
        except sqlite3.Error:
            pass
    for conv in sorted(brain.iterdir()):
        f = conv / ".system_generated" / "logs" / "transcript_full.jsonl"
        if not f.is_file():
            continue
        s = Session("antigravity", conv.name, str(f))
        title, ws = titles.get(conv.name, ("", ""))
        s.title = title
        ws = ws.replace("file://", "")
        s.cwd = ws.split(",")[0].strip("[]\"' ") if ws else ""
        try:
            with f.open(encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    try:
                        d = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    t = d.get("type")
                    if t == "USER_INPUT":
                        s.add("user", _agy_user(str(d.get("content") or "")), d.get("created_at"))
                    elif t == "PLANNER_RESPONSE":
                        s.add("assistant", str(d.get("content") or ""), d.get("created_at"))
        except OSError:
            continue
        if s.turns:
            if not s.title:
                s.title = s.turns[0][1][:80].replace("\n", " ")
            yield s


def src_codex() -> Iterator[Session]:
    root = HOME / ".codex" / "sessions"
    if not root.is_dir():
        return
    for f in sorted(root.rglob("rollout-*.jsonl")):
        s = Session("codex", f.stem, str(f))
        try:
            with f.open(encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    try:
                        d = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    p = d.get("payload") or {}
                    if d.get("type") == "session_meta":
                        s.cwd = str(p.get("cwd") or "")
                        s.start = _parse_ts(d.get("timestamp"))
                        continue
                    if d.get("type") != "response_item" or p.get("type") != "message":
                        continue
                    role = p.get("role")
                    if role not in ("user", "assistant"):
                        continue
                    text = _text_blocks(p.get("content"))
                    if role == "user" and INJECTED.match(text):
                        continue
                    s.add(role, text, d.get("timestamp"))
        except OSError:
            continue
        if s.turns:
            s.title = s.turns[0][1][:80].replace("\n", " ")
            yield s


def src_copilot() -> Iterator[Session]:
    root = HOME / ".copilot"
    state = root / "session-state"
    seen: set[str] = set()
    if state.is_dir():
        for conv in sorted(state.iterdir()):
            f = conv / "events.jsonl"
            if not f.is_file():
                continue
            s = Session("copilot", conv.name, str(f))
            try:
                with f.open(encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        try:
                            d = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        t = d.get("type")
                        data = d.get("data") or {}
                        if t == "session.start":
                            s.cwd = str(((data.get("context") or {}).get("cwd")) or "")
                            s.start = _parse_ts(d.get("timestamp"))
                        elif t == "user.message":
                            s.add("user", str(data.get("content") or ""), d.get("timestamp"))
                        elif t == "assistant.message":
                            s.add("assistant", str(data.get("content") or ""), d.get("timestamp"))
            except OSError:
                continue
            if s.turns:
                s.title = s.turns[0][1][:80].replace("\n", " ")
                seen.add(conv.name)
                yield s
    db = root / "session-store.db"
    if db.is_file():
        try:
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            sessions = {r[0]: (r[1], r[2], r[3]) for r in con.execute("select id, cwd, summary, created_at from sessions")}
            rows = con.execute("select session_id, turn_index, user_message, assistant_response, timestamp from turns order by session_id, turn_index").fetchall()
            con.close()
        except sqlite3.Error:
            return
        by: dict[str, list] = {}
        for sid, idx, um, ar, ts in rows:
            if sid in seen:
                continue
            by.setdefault(sid, []).append((um, ar, ts))
        for sid, turns in by.items():
            s = Session("copilot", sid, str(db))
            cwd, summary, created = sessions.get(sid, ("", "", None))
            s.cwd = cwd or ""
            s.title = (summary or "")[:80]
            s.start = _parse_ts(created)
            for um, ar, ts in turns:
                s.add("user", um or "", ts)
                s.add("assistant", ar or "", ts)
            if s.turns:
                if not s.title:
                    s.title = s.turns[0][1][:80].replace("\n", " ")
                yield s


ADAPTERS = {
    "claude-code": src_claude_code,
    "gemini-cli": src_gemini_cli,
    "antigravity": src_antigravity,
    "codex": src_codex,
    "copilot": src_copilot,
}

# ----------------------------------------------------------------------------- çıktı

def block(s: Session, cap: int) -> str:
    when = s.start.strftime("%Y-%m-%d %H:%M") if s.start else "tarih yok"
    head = f"### Oturum ({when} UTC) {s.source}: {s.title or 'başlık yok'}\n\n"
    meta = f"**Kaynak:** {s.source} · **Proje:** `{_short_home(s.cwd) if s.cwd else '?'}` · id `{s.sid[:12]}`\n\n"
    lines = []
    for role, text in s.turns:
        label = "**User:**" if role == "user" else "**Assistant:**"
        lines.append(f"{label} {_clean(text, cap)}\n")
    return head + meta + "\n".join(lines)


def part_header(source: str, month: str, n: int) -> str:
    return (
        f"# Günlük Log: {month} (içe aktarım, {source}, parça {n:03d})\n\n"
        f"Kaynak: yerel {source} geçmişi (import-history.py). Bu dosya makine tarafından yazıldı.\n\n"
        "## Oturumlar\n\n"
    )


def plan_parts(sessions: list[Session], source: str, cap: int, part_chars: int):
    months: dict[str, list[Session]] = {}
    for s in sessions:
        m = s.start.strftime("%Y-%m") if s.start else "0000-00"
        months.setdefault(m, []).append(s)
    parts = []  # (filename, month, [blocks], chars, n_sessions)
    for month in sorted(months):
        n = 1
        buf: list[str] = []
        size = 0
        count = 0
        for s in months[month]:
            b = block(s, cap)
            if buf and size + len(b) > part_chars:
                parts.append((f"import-{source}-{month}-part-{n:03d}.md", month, buf, size, count))
                n += 1
                buf, size, count = [], 0, 0
            buf.append(b)
            size += len(b)
            count += 1
        if buf:
            parts.append((f"import-{source}-{month}-part-{n:03d}.md", month, buf, size, count))
    return parts



def _sir_maskele(text: str) -> str:  # [BEYIN-PATCH sir] vault'a yazılmadan önce tanınan sırları maskele
    try:
        import _sir_suzgec

        return _sir_suzgec.maskele(text)[0]
    except Exception:  # noqa: BLE001 — süzgeç yazımı asla kırmasın
        return text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, choices=SOURCES + ("all",))
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--preview", action="store_true")
    g.add_argument("--write", action="store_true")
    ap.add_argument("--min-turns", type=int, default=2)
    ap.add_argument("--since", type=str, default=None)
    ap.add_argument("--turn-cap", type=int, default=3000)
    ap.add_argument("--part-chars", type=int, default=150_000)
    a = ap.parse_args()

    since = _parse_ts(a.since + "T00:00:00+00:00") if a.since else None
    sources = SOURCES if a.source == "all" else (a.source,)
    grand = 0
    for source in sources:
        total = 0
        kept: list[Session] = []
        skipped_short = skipped_old = 0
        raw_chars = 0
        for s in ADAPTERS[source]():
            total += 1
            raw_chars += s.chars
            if len(s.turns) < a.min_turns:
                skipped_short += 1
                continue
            if since and s.start and s.start < since:
                skipped_old += 1
                continue
            kept.append(s)
        kept.sort(key=lambda s: s.start or dt.datetime.min.replace(tzinfo=dt.timezone.utc))
        parts = plan_parts(kept, source, a.turn_cap, a.part_chars)
        out_chars = sum(p[3] for p in parts)
        dates = [s.start for s in kept if s.start]
        span = f"{min(dates):%Y-%m-%d} → {max(dates):%Y-%m-%d}" if dates else "-"
        print(f"\n== {source} ==")
        print(f"oturum: {total}  alınan: {len(kept)}  kısa(<{a.min_turns} tur): {skipped_short}  eski: {skipped_old}")
        print(f"tarih: {span}   ham metin: {raw_chars:,} kr → yazılacak: {out_chars:,} kr   part: {len(parts)}")
        print(f"derleme yükü: {len(parts)} Sonnet çağrısı ≈ {-(-len(parts) // 3)} akşam (turda 3); "
              f"gece takvimiyle hızlandırmak için yazdıktan sonra: beyin takvim")
        for fn, month, blocks, size, count in parts[:12]:
            exists = (DAILY / fn).exists()
            print(f"  {fn}  {count} oturum  {size:,} kr{'  [VAR, atlanır]' if exists else ''}")
        if len(parts) > 12:
            print(f"  … +{len(parts) - 12} part")
        if a.write:
            DAILY.mkdir(parents=True, exist_ok=True)
            written = 0
            for fn, month, blocks, size, count in parts:
                target = DAILY / fn
                if target.exists():
                    continue
                target.write_text(_sir_maskele(part_header(source, month, int(fn.rsplit("-", 1)[1][:3])) + "\n".join(blocks)), encoding="utf-8")
                written += 1
            print(f"yazıldı: {written} dosya → {DAILY}")
            grand += written
    if a.write:
        print(f"\nTOPLAM yazılan: {grand}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
