#!/bin/bash
# dogrula.sh [zip|dizin]: paketi (zip ya da klonlanmış depo) geçici HOME'larda kurar ve sınar. Varsayılan: dist/
# altındaki en yeni zip. İki bağımsız kurulum (A/B ve C) aynı anda koşar.
# Her kontrol "== ad" başlığıyla basılır; sonda BEKLENEN değerlerle karşılaştırılan özet ve "HATA: N".
# Gerçek ~/.claude, crontab ve vault'a dokunmaz: HOME geçici, crontab BEYIN_CRONTAB ile dosyaya yönlenir.
set -u
KOK=$(CDPATH= cd "$(dirname "$0")/.." && pwd)
ZIP="${1:-$(ls -t "$KOK"/dist/beyin-*.zip 2>/dev/null | head -n 1)}"
[ -e "$ZIP" ] || { echo "yok: ${ZIP:-dist/*.zip} (önce uret/paketle.sh)"; exit 2; }
ZIP=$(CDPATH= cd "$(dirname "$ZIP")" && pwd)/$(basename "$ZIP")
S=$(mktemp -d "${TMPDIR:-/tmp}/beyin-dogrula.XXXXXX")
trap 'rm -rf "$S"' EXIT
HATA=0
bekle() {  # bekle <ad> <beklenen> <gerçek>
  if [ "$2" = "$3" ]; then printf '  ✓ %s = %s\n' "$1" "$3"; else printf '  ✗ %s: beklenen %s, gelen %s\n' "$1" "$2" "$3"; HATA=$((HATA+1)); fi
}
if [ -d "$ZIP" ]; then
  P="$ZIP"; echo "dizin: $P"
else
  echo "zip: $ZIP ($(du -h "$ZIP" | cut -f1), $(unzip -Z1 "$ZIP" | grep -vc '/$') dosya)"
  echo "== zip bütünlüğü"
  bekle "unzip -t" 0 "$(unzip -tq "$ZIP" >/dev/null 2>&1; echo $?)"
  ( cd "$S" && unzip -q "$ZIP" )
  P=$(ls -d "$S"/beyin-*/ | head -n 1); P=${P%/}
fi

echo "== sızıntı taraması (paket içeriği)"
"$KOK/uret/sizinti.sh" "$P" | tail -n 6
bekle "sızıntı" 0 "$("$KOK/uret/sizinti.sh" "$P" | tail -n 1 | awk '{print $2}')"

kur() {  # kur <home> <argümanlar…>
  local h="$1"; shift
  HOME="$h" VAULT="$h/Beyin" USER_NAME="Deneme Kişi" COMPANION="Echo" USER_BIO="Test kullanıcısı." CPUSET= \
    "$P/kur.sh" "$@" </dev/null 2>&1
}
rapor() { grep -E '^\[6/6\]' | sed -E 's/.*yazıldı=([0-9]+).*aynı\/atlandı=([0-9]+).*çakışma\(\.yeni\)=([0-9]+).*/\1 \2 \3/'; }

bekle "ayrılan modül ve üçüncü taraf logosu yok" 0 "$(find "$P" -not -path '*/.git/*' \( -iname '*cosam*' -o -path '*/moduller/sunum*' -o -name 'obsidian.png' \) | wc -l | tr -d ' ')"
bekle "LICENSE ve NOTICE var" 2 "$(ls "$P/LICENSE" "$P/NOTICE" 2>/dev/null | wc -l | tr -d ' ')"
HB="$S/b"; mkdir -p "$HB"; VB="$HB/Beyin"
kur "$HB" --hepsi > "$S/c1.txt" & C_PID=$!   # C bölümünün kurulumu, ayrı HOME

echo "== A. yalnız çekirdek"
HA="$S/a"; mkdir -p "$HA"
O1=$(kur "$HA" --yalniz-cekirdek); echo "$O1" | grep -E '^\[|motor' | sed 's/^/  /'
bekle "motor" "motor: 1" "$(echo "$O1" | grep -o 'motor: [01]')"
bekle "2. tur yazılan/çakışma" "0 0" "$(kur "$HA" --yalniz-cekirdek | rapor | awk '{print $1, $3}')"
V="$HA/Beyin"
bekle "çözülmemiş yer tutucu" 0 "$(grep -rl --exclude-dir=.git '{{[A-Z_]*}}' "$HA" 2>/dev/null | wc -l)"
bekle "artık modül işareti" 0 "$(grep -rl --exclude-dir=.git '<!-- /\?modul' "$HA" 2>/dev/null | wc -l)"
bekle "çekirdekte yz metni (CLAUDE.md, Kurallar)" 0 "$(cat "$V/CLAUDE.md" "$V/🔮 850-Companion/Kurallar.md" | grep -c 'yz ')"
bekle "çekirdekte modül-yok cümlesi" 1 "$(grep -c 'Uzun okuma ve bağımsız paralel işte alt ajan serbest' "$V/🔮 850-Companion/Kurallar.md")"
bekle "çekirdek settings hook'ları" "pre-compact prompt-counter session-end session-start yazma-bekci" \
  "$(grep -o 'global-wrap.sh\\" [a-z-]*' "$HA/.claude/settings.json" | awk '{print $2}' | sort | xargs)"
bekle "vektör/terminal/yz dosyası yok" 0 "$(ls "$V/.claude/hooks/recall.sh" "$V/.claude/scripts/beyin-panel.sh" "$HA/.local/bin/yz" 2>/dev/null | wc -l)"
bekle "beyin ara (modülsüz grep)" 0 "$(HOME="$HA" "$HA/.local/bin/beyin" ara "Kurallar" >/dev/null 2>&1; echo $?)"

echo "== B. hepsi (aynı HOME'a sonradan modül ekleme)"
O2=$(kur "$HA" --hepsi); echo "$O2" | grep -E '^\[|motor|ÇAKIŞMA' | sed 's/^/  /'
bekle "motor" "motor: 1" "$(echo "$O2" | grep -o 'motor: [01]')"
bekle "2. tur yazılan" 0 "$(kur "$HA" --hepsi | rapor | awk '{print $1}')"
bekle "moduller.txt" 12 "$(grep -vc '^#' "$V/.claude/moduller.txt")"
bekle "settings.beyin.json (birleştirilecek hook'lar)" "panel-kapat panel-kapat panel-post panel-pre pre-compact prompt-counter recall session-end session-start yazma-bekci" \
  "$(grep -o 'global-wrap.sh\\" [a-z-]*' "$HA/.claude/settings.beyin.json" | awk '{print $2}' | sort | xargs)"
bekle "YZ_CALLER env'i" 1 "$(grep -c '"YZ_CALLER": "claude"' "$HA/.claude/settings.beyin.json")"

echo "== C. hepsi, temiz HOME"
wait "$C_PID"; O3=$(cat "$S/c1.txt")
bekle "motor" "motor: 1" "$(echo "$O3" | grep -o 'motor: [01]')"
bekle "2. tur yazılan/çakışma" "0 0" "$(kur "$HB" --hepsi | rapor | awk '{print $1, $3}')"
bekle "çözülmemiş yer tutucu" 0 "$(grep -rl --exclude-dir=.git '{{[A-Z_]*}}' "$HB" 2>/dev/null | wc -l)"
bekle "artık modül işareti" 0 "$(grep -rl --exclude-dir=.git '<!-- /\?modul' "$HB" 2>/dev/null | wc -l)"
bekle "yz bölümü vault CLAUDE.md'de" 1 "$(grep -c '^## Modeller arası yönlendirme' "$VB/CLAUDE.md")"
bekle "modül-yok cümlesi gitti" 0 "$(grep -c 'Uzun okuma ve bağımsız paralel işte alt ajan serbest' "$VB/🔮 850-Companion/Kurallar.md")"
bekle "CPU maddesi sözleşmede" 1 "$(grep -c 'CPU sınırı' "$HB/.claude/CLAUDE.md")"
bekle "skill'ler" "kayit orkestra proje-kur yayinGrafik yz" "$(ls "$HB/.claude/skills" | xargs)"
bekle "makeGraph.sh çalıştırılabilir" 1 "$([ -x "$HB/.claude/skills/yayinGrafik/makeGraph.sh" ] && echo 1 || echo 0)"
bekle "settings.json tüm hook'lar" "panel-kapat panel-kapat panel-post panel-pre pre-compact prompt-counter recall session-end session-start yazma-bekci" \
  "$(grep -o 'global-wrap.sh\\" [a-z-]*' "$HB/.claude/settings.json" | awk '{print $2}' | sort | xargs)"

echo "== D. motor"
bekle "sır süzgeci birim testi" OK "$(cd "$VB/.claude/scripts" && python3 -m unittest test_sir_suzgec 2>&1 | tail -n 1)"
ss() { python3 -c 'import json,sys
d=sys.stdin.read()
if not d.strip(): print("BOŞ"); sys.exit()
c=json.loads(d)["hookSpecificOutput"]["additionalContext"]; print(c.splitlines()[0])'; }
bekle "açılış (global-wrap)" "[Hafıza: Kurallar]" "$(printf '{"session_id":"t1"}' | HOME="$HB" CLAUDE_PROJECT_DIR="$VB" "$VB/.claude/hooks/global-wrap.sh" session-start | ss)"
bekle "codex'e açılış (dış enjeksiyon=0)" "BOŞ" "$(printf '{"session_id":"t2"}' | HOME="$HB" CLAUDE_PROJECT_DIR="$VB" "$VB/.codex/hooks/session-start.sh" | ss)"
G=$(cd "$VB/.claude/scripts" && HOME="$HB" python3 - "$HB" <<'PY'
import os, sys
from pathlib import Path
import flush
h = sys.argv[1]
os.environ.pop("BEYIN_GIZLI_DIZINLER", None)
r = [flush._is_gizli({"cwd": f"{h}/Works/x"}, Path("/t/a.jsonl"))]
os.environ["BEYIN_GIZLI_DIZINLER"] = "Works/x, /mutlak/y"
r += [flush._is_gizli({"cwd": f"{h}/Works/x/alt"}, Path("/t/a.jsonl")),
      flush._is_gizli({"cwd": f"{h}/Works/xy"}, Path("/t/a.jsonl")),
      flush._is_gizli({}, Path(f"/p/{h.replace('/', '-')}-Works-x/a.jsonl")),
      flush._is_gizli({"cwd": "/mutlak/y"}, Path("/t/a.jsonl"))]
print(" ".join("1" if x else "0" for x in r))
PY
)
bekle "gizli dizin (boş, alt, dış, transkript, mutlak)" "0 1 0 1 1" "$G"
bekle "yz çağıransız" 2 "$(HOME="$HB" YZ_CALLER= CLAUDECODE= "$HB/.local/bin/yz" sor x >/dev/null 2>&1; echo $?)"
bekle "companion_arsiv dry-run" 0 "$(cd "$VB" && python3 .claude/scripts/companion_arsiv.py >/dev/null 2>&1; echo $?)"

bekle "vault kurulum deposunda olamaz" 1 "$(HOME="$S/x" VAULT="$P" USER_NAME=a COMPANION=b USER_BIO=c CPUSET= "$P/kur.sh" --yalniz-cekirdek </dev/null >/dev/null 2>&1; echo $?)"
W="$VB/.claude/hooks/global-wrap.sh"
yb() {  # yb <dosya> <BEYIN_INVOKED_BY> <komut…> -> çıkış kodu
  local f="$1" kim="$2"; shift 2
  printf '{"tool_name":"Write","tool_input":{"file_path":"%s"}}' "$f" | HOME="$HB" CLAUDE_PROJECT_DIR="$HB" BEYIN_INVOKED_BY="$kim" "$@" >/dev/null 2>&1; echo $?
}
bekle "yazma bekçisi (daily, knowledge, başka, muaf)" "2 2 0 0" \
  "$(yb "$VB/daily/x.md" "" "$W" yazma-bekci) $(yb "$VB/knowledge/concepts/x.md" "" "$W" yazma-bekci) $(yb "$VB/x.md" "" "$W" yazma-bekci) $(yb "$VB/daily/x.md" flush "$VB/.claude/hooks/yazma-bekci.sh")"

echo "== D2. rüya turu (sahte claude, sahte transkript, sahte crontab)"
python3 - "$HB" "$S" <<'PY'
import datetime as dt, json, pathlib, sys
home, s = map(pathlib.Path, sys.argv[1:])
simdi = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
for i in (1, 2):
    d = home / ".claude/projects" / f"-home-deneme-proje{i}"
    d.mkdir(parents=True, exist_ok=True)
    satir = [json.dumps({"type": "user", "timestamp": simdi, "cwd": f"/home/deneme/proje{i}", "message": {"content": m}})
             for m in ("hayır, birim Pa değil kPa", "yine aynı hata, kPa yaz")]
    (d / f"oturum{i}00.jsonl").write_text("\n".join(satir), encoding="utf-8")
eski = (dt.date.today() - dt.timedelta(days=60)).isoformat()
t = home / "Beyin/🔮 850-Companion/Threads.md"
ek = (f"### Thread: eski-konu\n**Status:** 🟡 {eski}. yarım\n\n"
      f"### Thread: eski-sablon\n**Status:** 🟢 Active, {eski}\n\n## Closed Threads")
t.write_text(t.read_text(encoding="utf-8").replace("## Closed Threads", ek), encoding="utf-8")
(s / "ruya-crontab").write_text("# SON: 2020-01-01\n0 4 * * 1 /bin/ls >> /dev/null\n0 5 * * 1 /bin/ls\n"
                                "0 6 * * 1 /usr/bin/python3 \"/yok/bos luk/x.py\" >> \"/yok/x.log\"\n")
anahtar = "AI" + "za" + "B" * 35
c = s / "sahte-claude"
c.write_text(f"""#!{sys.executable}
import sys
p = sys.stdin.read()
if '--- OTURUMLAR ---' in p:
    print('[{{"tur": "duzeltme", "ozet": "birim", "oturumlar": []}}]')
elif 'HAFIZA DOSYALARI' in p:
    print('## Öneriler\\n\\n### Öneri 1 — birim\\n- **Kanıt:** {anahtar}')
""", encoding="utf-8")
c.chmod(0o755)
PY
RY="$VB/🔮 850-Companion/Ruya"
kanca() { printf '{"session_id":"%s"}' "$2" | HOME="$HB" CLAUDE_PROJECT_DIR="$1" "$W" session-start \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["hookSpecificOutput"]["additionalContext"].count("Bekleyen rüya raporu"))'; }
bekle "rapor yokken açılış satırı" 0 "$(kanca "$VB" r0)"
HOME="$HB" BEYIN_CLAUDE="$S/sahte-claude" python3 "$VB/.claude/scripts/ruya.py" --crontab "$S/ruya-crontab" > "$S/ruya.txt" 2>&1; RC=$?
bekle "rüya çıkış kodu" 0 "$RC"; [ "$RC" = 0 ] || tail -n 5 "$S/ruya.txt"
bekle "rapor (durum, öneri, yoklama, zamanlı)" "bekliyor 1 2 2" "$(cat "$RY"/*.md 2>/dev/null | sed -nE 's/^(status|oneri|yoklama|zamanli): //p' | xargs)"
bekle "tırnaklı cron yolu bulundu" 1 "$(cat "$RY"/*.md 2>/dev/null | grep -c 'komut diskte yok: `/yok/bos luk/x.py`')"
bekle "rapordaki anahtar maskeli" "0 1" "$(cat "$RY"/*.md 2>/dev/null | grep -c 'BBBBBBBB') $(cat "$RY"/*.md 2>/dev/null | grep -c 'REDACTED')"
bekle "açılış satırı (vault, başka proje)" "1 0" "$(kanca "$VB" r1) $(kanca "$HB" r2)"
printf '## Session: 2026-01-01 (deneme: x)\n`/9.43` `/kayit` `~/yok/dosya.md`\n' > "$VB/🔮 850-Companion/Last-Session.md"
E=$(printf '{"session_id":"r3"}' | HOME="$HB" CLAUDE_PROJECT_DIR="$HB" "$W" session-start | grep -o 'bulunamayan: [^\\]*')
bekle "eksik yol uyarısı (sayı/slash komutu, gerçek yol)" "0 1" "$(echo "$E" | grep -cE '9\.43|kayit') $(echo "$E" | grep -c 'yok/dosya')"

echo "== D3. BM25 ve hibrit arama (sentetik depo, Ollama yok)"
if python3 -c 'import numpy' 2>/dev/null; then
  H=$(cd "$VB/.claude/scripts" && env -u BEYIN_ARAMA -u BEYIN_ARAMA_CLI HOME="$HB" python3 - <<'PY'
import numpy as np, _bm25, _vektor, beyin_ara
m = lambda ad, metin: {"source": ad, "chunk": 0, "sha": ad, "text": metin, "visibility": "internal"}
meta = [m("yakin", "genel bir konu hakkında uzun not"), m("hedef", "qx7731 kimlikli kayıt"), m("diger", "başka bir konu")]
cos = np.array([0.75, 0.74, 0.10], dtype=np.float32)
_vektor.query_scores = lambda q, timeout=4.0: (cos, meta)
_bm25.kur(meta)
ilk = lambda: beyin_ara.search_hibrit("qx7731 nedir", 3, 0.70, 4.0)[0]["source"]
a = ilk()
meta[2]["sha"] = "degisti"
print(a, ilk(), beyin_ara.arama_yontemi(True), beyin_ara.arama_yontemi(False))
PY
)
  bekle "hibritte ilk, uyumsuz indekste ilk, CLI ve hook modu" "hedef yakin hibrit vektor" "$H"
else echo "  – ATLANDI: python3'te numpy yok, BM25 sınanmadı"; fi

echo "== E. gece takvimi (sahte crontab, sahte derleyici)"
export BEYIN_CRONTAB="$S/crontab" BEYIN_TAKVIM_DERLEYICI="$S/sahte_derle.py"
printf '0 3 * * * echo baska-is\n' > "$BEYIN_CRONTAB"
for i in 1 2 3 4 5 6 7; do printf 'parça %s\n' "$i" > "$VB/daily/import-claude-code-2026-0$i-part-001.md"; done
cat > "$BEYIN_TAKVIM_DERLEYICI" <<PY
import sys, json, hashlib, pathlib
S = pathlib.Path("$VB/.claude/scripts/.state"); S.mkdir(parents=True, exist_ok=True)
n = int(sys.argv[sys.argv.index("--max-calls") + 1]); p = S / "compile-state.json"
st = json.loads(p.read_text()) if p.exists() else {"ingested": {}, "runs": []}
for f in sorted(pathlib.Path("$VB/daily").glob("*.md")):
    h = hashlib.sha256(f.read_bytes()).hexdigest()
    if st["ingested"].get(f.name) != h and n > 0:
        st["ingested"][f.name] = h; n -= 1
st["last_status"] = "ok"; p.write_text(json.dumps(st))
PY
B="$HB/.local/bin/beyin"
bekle "durum: bekleyen parça" 7 "$(HOME="$HB" "$B" takvim | sed -n 's/^bekleyen içe aktarım parçası: \([0-9]*\).*/\1/p')"
bekle "durum: öneri (N=3, her gün)" "≈ 3 gece" "$(HOME="$HB" "$B" takvim --gece 3 | grep '^Öneri' | grep -o '≈ [0-9]* gece')"
HOME="$HB" "$B" takvim kur --gece 3 --saat 02:30 --gunler 1-5 >/dev/null
bekle "crontab satırı" "30 2 * * 1,2,3,4,5" "$(grep 'beyin-takvim' "$BEYIN_CRONTAB" | awk '{print $1, $2, $3, $4, $5}')"
bekle "ikinci kur reddedilir" 1 "$(HOME="$HB" "$B" takvim kur >/dev/null 2>&1; echo $?)"
for i in 1 2 3 4; do HOME="$HB" python3 "$VB/.claude/scripts/gecmis_takvim.py" calis --gece 3; done
bekle "turlar (derlenen)" "3 3 1" "$(grep -o 'tur: [0-9]*' "$VB/.claude/scripts/.state/takvim.log" | awk '{print $2}' | xargs)"
bekle "kuyruk bitince satır silindi" 0 "$(grep -c 'beyin-takvim' "$BEYIN_CRONTAB")"
bekle "başka cron işi korundu" 1 "$(grep -c 'baska-is' "$BEYIN_CRONTAB")"
unset BEYIN_CRONTAB BEYIN_TAKVIM_DERLEYICI

echo "== F. macOS statik taraması (çekirdek + platformu hepsi olan modüller)"
M=$( { find "$P/vault" "$P/home" -type f \( -name '*.sh' -o -path '*/.local/bin/*' \); \
       for m in "$P"/moduller/*/; do grep -q '^platform=linux' "$m/modul.conf" && continue; \
         [ "$(basename "$m")" = yz ] && continue; find "$m" -type f \( -name '*.sh' -o -path '*/.local/bin/*' \); done; } \
     | while IFS= read -r f; do head -n 1 "$f" | grep -q 'sh' || continue
         grep -nHE 'declare -A|\$\{[A-Za-z_]+(,,|\^\^)\}|\bmapfile\b|\breadarray\b|sed -i( |$)|stat -c|readlink -f|\bflock\b|^[^#]*\btimeout [0-9]|xargs -r|\btac\b|find .* -printf' "$f" \
           | grep -v '|| *:' | grep -v 'stat -f' ; done | grep -v 'lib.sh:.*stat -c %Y' )
[ -n "$M" ] && echo "$M" | sed 's/^/  /'
bekle "bash 3.2 / BSD uyumsuzluğu" 0 "$(printf '%s' "$M" | grep -c .)"

echo "== G. Python 3.9 sözdizimi (macOS'un sistem python3'ü 3.9; AST denetimi, koşum değil)"
bekle "3.9'a aykırı dosya" 0 "$(python3 - "$P" <<'PY2'
import ast, pathlib, re, sys
n = 0
for p in pathlib.Path(sys.argv[1]).rglob("*.py"):
    s = p.read_text(encoding="utf-8")
    try:
        ast.parse(s, feature_version=(3, 9))
    except SyntaxError as e:
        print(f"  {p}:{e.lineno} {e.msg}", file=sys.stderr); n += 1; continue
    if "from __future__ import annotations" not in s and re.search(r"(->|:)\s*[^=\n#]*\b(str|int|float|dict|list|Path|bool|tuple|set)\b[^=\n#]*\|", s):
        print(f"  {p}: PEP 604 açıklaması __future__ olmadan", file=sys.stderr); n += 1
print(n)
PY2
)"

echo
echo "HATA: $HATA"
[ "$HATA" = 0 ]
