#!/usr/bin/env python3
"""daily/ ve knowledge/ makine yazar; elle Edit/Write/NotebookEdit'i engeller (PreToolUse, exit 2).

Derleyici bu klasörleri hash ile izliyor, elle düzenleme çift derletir. Muafiyet: BEYIN_INVOKED_BY dolu süreçler
(flush/compile'ın kendi `claude -p` çağrıları); global-wrap.sh bunları zaten hook'a sokmuyor, burada ikinci kez
denetlenir. Vault, bu dosyanın konumundan bulunur.
Bilinen boşluk: Bash üzerinden yazma (sed -i) engellenmez; amaç kaza önlemek.
Bekçinin kendi hatası oturumu kilitlemez: okunamayan girdi → exit 0.
"""
import json
import os
import sys
from pathlib import Path

KORUNAN = ("daily", "knowledge")
VAULT = Path(__file__).resolve().parent.parent.parent


def main() -> int:
    if os.environ.get("BEYIN_INVOKED_BY"):
        return 0
    try:
        p = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    if not isinstance(p, dict) or p.get("tool_name") not in ("Edit", "Write", "NotebookEdit"):
        return 0
    ti = p.get("tool_input") or {}
    yol = ti.get("file_path") or ti.get("notebook_path") or ""
    if not yol:
        return 0
    try:
        gercek = Path(yol).expanduser().resolve()
    except (OSError, RuntimeError):
        return 0
    for ad in KORUNAN:
        kok = VAULT / ad
        if gercek == kok or kok in gercek.parents:
            print(
                f"Engellendi: {kok}/ makine yazar (flush/compile), elle düzenlenmez; derleyici hash ile izliyor, "
                "elle düzenleme çift derletir. Düzeltme gerekiyorsa kaynağı (oturum, Last-Session, Kurallar) "
                "düzelt ya da kullanıcıya sor.",
                file=sys.stderr,
            )
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
