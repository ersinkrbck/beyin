#!/usr/bin/env python3
"""moduller/*/modul.conf → MODULLER.md (tek kaynak: modul.conf; elle düzenleme yapılmaz)."""
from pathlib import Path

KAYNAK = Path(__file__).resolve().parent.parent


def oku(p: Path) -> dict[str, str]:
    d = {}
    for satir in p.read_text(encoding="utf-8").splitlines():
        if "=" in satir and not satir.startswith("#"):
            k, v = satir.split("=", 1)
            d[k.strip()] = v.strip()
    return d


mods = sorted(((oku(p), p.parent.name) for p in (KAYNAK / "moduller").glob("*/modul.conf")),
              key=lambda x: int(x[0].get("sira", 999)))
out = [
    "# Modüller",
    "",
    "<!-- Bu dosya uret/moduller_md.py ile moduller/*/modul.conf'tan üretilir; elle düzenleme. -->",
    "",
    "Çekirdek her zaman kurulur (README §3). Aşağıdakiler `./kur.sh --ile <ad>[,<ad>…]` ile eklenir; sonradan",
    "eklemek için aynı komut yeniden çalıştırılır. \"Nerede kullanıyorum\" satırları yazarın kendi kullanımıdır.",
    "",
    "| Modül | Ne | Platform |",
    "|---|---|---|",
]
for d, ad in mods:
    out.append(f"| `{ad}` | {d.get('baslik', '')} | {'yalnız Linux' if d.get('platform') == 'linux' else 'Linux; macOS (test edilmedi)'} |")
for d, ad in mods:
    out += ["", f"## `{ad}` — {d.get('baslik', '')}", "",
            f"- **Ne yapar:** {d.get('aciklama', '')}",
            f"- **Nerede kullanıyorum:** {d.get('kullanim', '')}",
            f"- **Ne ister:** {d.get('gerekir', '—')}"]
(KAYNAK / "MODULLER.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"MODULLER.md: {len(mods)} modül")
