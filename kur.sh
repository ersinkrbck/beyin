#!/bin/bash
# Beyin — kur.sh: çekirdeği ve seçilen modülleri bir makineye kurar.
#
#   ./kur.sh                      etkileşimli: soruları sorar, modül listesini gösterir
#   ./kur.sh --liste              modülleri ve ne işe yaradıklarını göster, çık
#   ./kur.sh --ile vektor,yz      çekirdek + seçilen modüller
#   ./kur.sh --hepsi              çekirdek + bu platformda çalışan tüm modüller
#   ./kur.sh --yalniz-cekirdek    soru sormadan yalnız çekirdek
#
# Değişkenler (env ile ver; boş bırakılanlar terminalden sorulur):
#   VAULT       vault yolu                      (varsayılan ~/Beyin)
#   USER_NAME   adın
#   USER_BIO    1-2 cümle: ne iş yapıyorsun, beyni ne için kullanacaksın
#   COMPANION   yapay zekâ ortağının adı
#   CPUSET      taskset aralığı, örn. 0-51; boş = sınır yok (varsayılan boş)
#   DRY_RUN=1   hiçbir şey yazma, ne yapacağını göster
#
# İlkeler: var olan dosyanın ÜZERİNE YAZMAZ. Aynıysa atlar, farklıysa yanına `<dosya>.yeni` koyar ve sonunda
# listeler. Silme yok, anahtar yazma yok. Tekrar çalıştırmak güvenli; sonradan modül eklemek için de aynı komut.
# macOS'un bash 3.2'siyle uyumlu yazıldı (ilişkisel dizi, ${x,,}, mapfile yok).
set -u
HERE=$(CDPATH= cd "$(dirname "$0")" && pwd)
DRY_RUN="${DRY_RUN:-0}"
OS=$(uname -s)
case "$OS" in Darwin) PLATFORM=macos ;; *) PLATFORM=linux ;; esac
SURUM=$(cat "$HERE/vault/.beyin-version" 2>/dev/null || echo "?")

die() { printf 'KURULUM DURDU: %s\n' "$*" >&2; exit 1; }
say() { printf '%s\n' "$*"; }
conf() { sed -n "s/^$2=//p" "$HERE/moduller/$1/modul.conf" | head -n 1; }   # conf <modül> <anahtar>

MODULLER=$(for d in "$HERE"/moduller/*/; do m=$(basename "$d"); printf '%s %s\n' "$(conf "$m" sira)" "$m"; done \
  | sort -n | awk '{print $2}')

uygun() {  # uygun <modül>: bu platformda kurulabilir mi
  case "$(conf "$1" platform)" in linux) [ "$PLATFORM" = linux ] ;; *) return 0 ;; esac
}

liste() {
  say "Beyin $SURUM — modüller (çekirdek her zaman kurulur). Ayrıntı: MODULLER.md"
  for m in $MODULLER; do
    not=""; uygun "$m" || not="  [bu platformda yok]"
    printf '  %-14s %s%s\n' "$m" "$(conf "$m" baslik)" "$not"
  done
}

# ---------- argümanlar ----------
SECIM=""; MOD_VERILDI=0
while [ $# -gt 0 ]; do
  case "$1" in
    --liste) liste; exit 0 ;;
    --ile) [ $# -ge 2 ] || die "--ile bir liste ister (ör. --ile vektor,yz)"; SECIM=$(printf '%s' "$2" | tr ',' ' '); MOD_VERILDI=1; shift ;;
    --ile=*) SECIM=$(printf '%s' "${1#--ile=}" | tr ',' ' '); MOD_VERILDI=1 ;;
    --hepsi) SECIM=$MODULLER; MOD_VERILDI=1 ;;
    --yalniz-cekirdek) SECIM=""; MOD_VERILDI=1 ;;
    -h|--yardim|--help) sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) die "bilinmeyen argüman: $1 (bkz. --yardim)" ;;
  esac
  shift
done

PYTHON3=$(command -v python3 || true)
[ -n "$PYTHON3" ] || die "python3 yok. Önce kur (Debian/Ubuntu: apt install python3; macOS: xcode-select --install)."
"$PYTHON3" -c 'import sys; sys.exit(sys.version_info < (3, 9))' || die "python3 3.9+ gerekli."
command -v git >/dev/null 2>&1 || die "git yok."
command -v claude >/dev/null 2>&1 || say "UYARI: claude CLI PATH'te yok; hook'lar kurulur ama özet/derleme claude ister."
[ "$PLATFORM" = macos ] && say "NOT: macOS'ta bu paket statik olarak kontrol edildi, gerçek bir Mac'te koşulmadı. Sorun çıkarsa README §7."

ask() {  # ask VAR "soru"
  local var="$1" q="$2"
  if [ -z "${!var:-}" ]; then
    [ -t 0 ] || die "$var boş ve terminal yok; env ile ver."
    printf '%s: ' "$q"; IFS= read -r "$var"
  fi
  [ -n "${!var:-}" ] || die "$var boş olamaz"
}
ask USER_NAME "Adın"
ask USER_BIO  "Ne iş yapıyorsun, bu beyni en çok ne için kullanacaksın (1-2 cümle)"
ask COMPANION "Yapay zekâ ortağına ne isim vermek istersin"
VAULT="${VAULT:-$HOME/Beyin}"
VAULT=$("$PYTHON3" -c 'import os,sys;print(os.path.abspath(os.path.expanduser(sys.argv[1])))' "$VAULT")
case "$VAULT/" in "$HERE"/*) die "vault ($VAULT) kurulum deposunun içinde olamaz; VAULT ile başka yol ver." ;; esac
[ "$VAULT" -ef "$HERE" ] && die "vault ile kurulum deposu aynı klasör ($HERE); VAULT ile başka yol ver."  # macOS: beyin = Beyin
VAULT_NAME=$(basename "$VAULT")
TODAY=$(date +%Y-%m-%d)
CPUSET="${CPUSET:-}"
USER_SLUG=$(printf '%s' "$USER_NAME" | "$PYTHON3" -c 'import sys,unicodedata,re;s=unicodedata.normalize("NFKD",sys.stdin.read()).encode("ascii","ignore").decode().lower();print(re.sub(r"[^a-z0-9]+","-",s).strip("-") or "beyin")')

if [ "$MOD_VERILDI" = 0 ] && [ -t 0 ]; then
  say ""; liste; say ""
  printf 'Hangi modüller? (virgülle; boş = yalnız çekirdek; "hepsi"): '
  IFS= read -r cevap
  case "$cevap" in hepsi) SECIM=$MODULLER ;; *) SECIM=$(printf '%s' "$cevap" | tr ',' ' ') ;; esac
fi

# Seçimi doğrula; bağımlılık ve platform
KURULACAK=""
for m in $SECIM; do
  [ -d "$HERE/moduller/$m" ] || die "bilinmeyen modül: $m (bkz. --liste)"
  if ! uygun "$m"; then say "ATLANDI: $m ($PLATFORM'da çalışmaz; $(conf "$m" platform) gerekir)"; continue; fi
  case " $KURULACAK " in *" $m "*) ;; *) KURULACAK="$KURULACAK $m" ;; esac
done
KURULACAK=${KURULACAK# }
secili() { case " $KURULACAK " in *" $1 "*) return 0 ;; *) return 1 ;; esac; }

say "Beyin $SURUM  vault=$VAULT  kullanıcı=$USER_NAME  ortak=$COMPANION  platform=$PLATFORM  cpuset='${CPUSET:-yok}'"
say "modüller: çekirdek${KURULACAK:+ + $KURULACAK}   dry_run=$DRY_RUN"

# ---------- yer tutucu doldurma ----------
render() {  # render <kaynak> -> stdout. Yer tutucuları doldurur; modül bloklarını seçime göre tutar ya da atar:
  #   <!-- modul:X --> … <!-- /modul:X -->          X kuruluysa kalır (işaretler silinir), değilse blok gider
  #   <!-- modul-yok:X --> … <!-- /modul-yok:X -->  tersi
  "$PYTHON3" - "$1" "$VAULT" "$VAULT_NAME" "$HOME" "$USER_NAME" "$USER_BIO" "$COMPANION" "$USER_SLUG" "$PYTHON3" "$TODAY" "$CPUSET" "$KURULACAK" <<'PY'
import re, sys
src,vault,vname,home,user,bio,comp,slug,py,today,cpuset,mods=sys.argv[1:]
try:
    s=open(src,encoding='utf-8').read()
except UnicodeDecodeError:
    sys.stdout.buffer.write(open(src,'rb').read()); sys.exit(0)
kurulu=set(mods.split())
def blok(m):
    tutulur = (m.group(2) in kurulu) != (m.group(1) == 'modul-yok')
    return m.group(3) if tutulur else ''
s=re.sub(r'<!-- (modul|modul-yok):(\S+) -->\n(.*?)<!-- /\1:\2 -->\n', blok, s, flags=re.S)
for k,v in {'VAULT_PATH':vault,'VAULT_NAME':vname,'HOME':home,'USER_NAME':user,'USER_BIO':bio,
            'COMPANION':comp,'USER_SLUG':slug,'PYTHON3':py,'TODAY':today,'CPUSET':cpuset}.items():
    s=s.replace('{{'+k+'}}',v)
sys.stdout.write(s)
PY
}

NEW=(); SKIPPED=0; WRITTEN=0
put() {  # put <kaynak> <hedef> [mode]
  local src="$1" dst="$2" mode="${3:-}" tmp
  tmp=$(mktemp); render "$src" > "$tmp"
  if [ -e "$dst" ]; then
    if cmp -s "$tmp" "$dst"; then SKIPPED=$((SKIPPED+1)); rm -f "$tmp"; return 0; fi
    dst="$dst.yeni"; NEW+=("$dst")
    if [ -e "$dst" ] && cmp -s "$tmp" "$dst"; then SKIPPED=$((SKIPPED+1)); rm -f "$tmp"; return 0; fi
  fi
  if [ "$DRY_RUN" = 1 ]; then say "  yazılacak: $dst"; rm -f "$tmp"; return 0; fi
  mkdir -p "$(dirname "$dst")"; mv "$tmp" "$dst"; chmod "${mode:-644}" "$dst"
  WRITTEN=$((WRITTEN+1))
}
link() {  # link <hedef> <link>
  [ -e "$2" ] || [ -L "$2" ] && return 0
  [ "$DRY_RUN" = 1 ] && { say "  symlink: $2 -> $1"; return 0; }
  mkdir -p "$(dirname "$2")"; ln -s "$1" "$2"
}

agac() {  # agac <kök>: <kök>/vault -> $VAULT, <kök>/home -> $HOME
  local kok="$1" f rel
  if [ -d "$kok/vault" ]; then
    while IFS= read -r -d '' f; do
      rel="${f#$kok/vault/}"
      case "$rel" in
        .claude/beyin.env.example) put "$f" "$VAULT/.claude/beyin.env" ;;
        .agents/hooks.json.example|.codex/hooks.json.example) ;;   # render script'leri üretir
        *.sh|.claude/scripts/bos_cekirdek.py|.claude/scripts/gecmis_takvim.py) put "$f" "$VAULT/$rel" 755 ;;
        *) put "$f" "$VAULT/$rel" ;;
      esac
    done < <(find "$kok/vault" -type f ! -name '*.pyc' ! -path '*/__pycache__/*' -print0)
  fi
  if [ -d "$kok/home" ]; then
    while IFS= read -r -d '' f; do
      rel="${f#$kok/home/}"
      case "$rel" in
        .claude/settings.json.example) ;;                           # adım 3'te birleştirilir
        .gemini/config/hooks.json.example|.codex/hooks.json.example) ;;
        .local/share/applications/beyin.desktop.template)
          [ "$PLATFORM" = linux ] && put "$f" "$HOME/.local/share/applications/$VAULT_NAME.desktop" 755 ;;
        .local/share/icons/*) [ "$PLATFORM" = linux ] && put "$f" "$HOME/$rel" ;;
        .local/bin/*|*.sh|*/makeGraph.sh) put "$f" "$HOME/$rel" 755 ;;
        *) put "$f" "$HOME/$rel" ;;
      esac
    done < <(find "$kok/home" -type f ! -name '*.pyc' ! -path '*/__pycache__/*' -print0)
  fi
}

# ---------- 1. çekirdek ----------
say "[1/6] çekirdek -> $VAULT ve \$HOME"
agac "$HERE"
link CLAUDE.md "$VAULT/AGENTS.md"

# ---------- 2. modüller ----------
say "[2/6] modüller: ${KURULACAK:-yok}"
for m in $KURULACAK; do
  say "  · $m — $(conf "$m" baslik)"
  agac "$HERE/moduller/$m"
done
secili terminal     && link "$VAULT/.claude/scripts/beyin-panel.sh" "$HOME/.local/bin/beyin-panel"
secili bos-cekirdek && link "$VAULT/.claude/scripts/bos_cekirdek.py" "$HOME/.local/bin/bos-cekirdek"
if secili coklu-harness; then
  link ../.claude/skills "$VAULT/.agents/skills"
  link ../.claude/hooks  "$VAULT/.codex/hooks"
fi
if [ "$DRY_RUN" != 1 ]; then
  mkdir -p "$VAULT/.claude"
  printf '%s\n' "# kur.sh ile kurulan modüller (beyin-doktor okur). Sonradan eklemek: kur.sh --ile <ad>" \
    $( { [ -f "$VAULT/.claude/moduller.txt" ] && grep -v '^#' "$VAULT/.claude/moduller.txt"; printf '%s\n' $KURULACAK; } | sort -u ) \
    > "$VAULT/.claude/moduller.txt"
fi

# ---------- 3. hook kablolaması ----------
say "[3/6] hook kablolaması"
PARCALAR=""
for m in $KURULACAK; do [ -f "$HERE/moduller/$m/settings.hooks.json" ] && PARCALAR="$PARCALAR $HERE/moduller/$m/settings.hooks.json"; done
AYAR=$(mktemp)
# Çekirdek settings örneği + modül parçaları tek JSON'da (aynı olay altındaki hook grupları eklenir).
"$PYTHON3" - "$HERE/home/.claude/settings.json.example" $PARCALAR > "$AYAR.src" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
for p in sys.argv[2:]:
    e = json.load(open(p, encoding="utf-8"))
    d.setdefault("env", {}).update(e.get("env", {}))
    for olay, gruplar in e.get("hooks", {}).items():
        d.setdefault("hooks", {}).setdefault(olay, []).extend(gruplar)
if not d.get("env"):
    d.pop("env", None)
json.dump(d, sys.stdout, ensure_ascii=False, indent=2); sys.stdout.write("\n")
PY
render "$AYAR.src" > "$AYAR"; rm -f "$AYAR.src"
if [ -f "$HOME/.claude/settings.json" ] && cmp -s "$AYAR" "$HOME/.claude/settings.json"; then
  SKIPPED=$((SKIPPED+1)); say "  ~/.claude/settings.json güncel ✓"
elif [ -f "$HOME/.claude/settings.json" ]; then
  put "$AYAR" "$HOME/.claude/settings.beyin.json"
  if grep -q 'global-wrap.sh' "$HOME/.claude/settings.json" 2>/dev/null; then
    say "  ~/.claude/settings.json zaten global-wrap.sh'yi çağırıyor. Yeni modül hook'ları için ~/.claude/settings.beyin.json ile karşılaştır."
  else
    say "  ELLE: ~/.claude/settings.json zaten var. ~/.claude/settings.beyin.json içindeki \"hooks\" (ve varsa \"env\")"
    say "        bloklarını kendi dosyana ekle (README §4)."
  fi
else
  put "$AYAR" "$HOME/.claude/settings.json"
  say "  ~/.claude/settings.json oluşturuldu"
fi
rm -f "$AYAR"
if secili coklu-harness && [ "$DRY_RUN" != 1 ]; then
  "$PYTHON3" "$VAULT/.claude/scripts/render_antigravity_hooks.py" --vault "$VAULT" >/dev/null && say "  $VAULT/.agents/hooks.json ✓"
  "$PYTHON3" "$VAULT/.claude/scripts/render_codex_hooks.py"       --vault "$VAULT" >/dev/null && say "  $VAULT/.codex/hooks.json ✓"
  put "$VAULT/.agents/hooks.json" "$HOME/.gemini/config/hooks.json"
  put "$VAULT/.codex/hooks.json"  "$HOME/.codex/hooks.json"
fi

# ---------- 4. sözdizimi ----------
say "[4/6] sözdizimi kontrolü"
OK=1
if [ "$DRY_RUN" != 1 ]; then
  for h in "$VAULT"/.claude/hooks/*.sh "$VAULT"/.claude/scripts/*.sh "$HOME/.local/bin/beyin"; do
    [ -f "$h" ] || continue; bash -n "$h" || { say "  bash -n HATA: $h"; OK=0; }
  done
  secili yz && { bash -n "$HOME/.local/bin/yz" || OK=0; }
  "$PYTHON3" -m py_compile "$VAULT"/.claude/scripts/*.py "$VAULT"/.claude/hooks/*.py 2>/dev/null \
    || "$PYTHON3" -m py_compile "$VAULT"/.claude/scripts/*.py || OK=0
  find "$VAULT/.claude" -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null
  LEFT=$(grep -rl "{{[A-Z_]*}}" "$VAULT/CLAUDE.md" "$VAULT/🔮 850-Companion" "$VAULT/.claude" "$HOME/.local/bin/beyin" \
         "$HOME/.claude/CLAUDE.md" "$HOME/.claude/settings.json" 2>/dev/null | grep -v '\.example$' || true)
  [ -z "$LEFT" ] || { say "  çözülmemiş yer tutucu: $LEFT"; OK=0; }
fi
say "  motor: $OK"

# ---------- 5. git ----------
say "[5/6] git"
if [ "$DRY_RUN" != 1 ] && [ ! -d "$VAULT/.git" ]; then
  ( cd "$VAULT" && git init -q && git add -A \
    && { git diff --cached --name-only | grep -qE 'settings\.local\.json$|(^|/)\.env$' && { git reset -q; die "gizli dosya sahnede; .gitignore'u kontrol et"; }; :; } \
    && git -c user.name="$USER_NAME" -c user.email="beyin@localhost" commit -q -m "$VAULT_NAME: Beyin $SURUM kuruldu" \
    && say "  ilk commit: $(git rev-parse --short HEAD)" )
else
  say "  git deposu zaten var ya da dry-run; commit atılmadı"
fi

# ---------- 6. rapor ----------
say "[6/6] rapor: yazıldı=$WRITTEN  aynı/atlandı=$SKIPPED  çakışma(.yeni)=${#NEW[@]}"
for n in ${NEW[@]+"${NEW[@]}"}; do say "  ÇAKIŞMA: $n  (mevcut dosyayla karşılaştır, elle birleştir)"; done
say ""
say "SIRADAKİLER (README §4):"
say "  1. Obsidian'da \"Open folder as vault\" ile $VAULT klasörünü bir kez aç."
say "  2. Claude Code hafızasını vault'ta görmek için: $VAULT/.claude/scripts/link-claude-memory.sh $VAULT"
say "  3. Eski sohbetlerin varsa (ChatGPT/Claude/Gemini dışa aktarımı): vault'ta claude aç, \"geçmişimi aktar\" de;"
say "     sonra 'beyin takvim' ile gece derleme takvimi kur (README §5)."
secili vektor       && say "  · vektor: Ollama + nomic-embed-text + venv (README §4.1), sonra: beyin sync --full"
secili ruya         && { say "  · ruya: crontab -e ile şu satırı ekle (Pazar 05:00; kur.sh crontab'a yazmaz):"
                         say "    0 5 * * 0 ${CPUSET:+taskset -c $CPUSET }$PYTHON3 \"$VAULT/.claude/scripts/ruya.py\" >> \"$VAULT/.claude/scripts/.state/ruya.log\" 2>&1"; }
secili yz           && say "  · yz: claude + (agy ya da codex) kurulu olmalı; Antigravity'den çağırırken --from agy."
secili yz && [ "$PLATFORM" = macos ] && say "    macOS: brew install coreutils ve gnubin'i PATH'in başına ekle (timeout, stat, sha1sum); 'yz is' çalışmaz (bwrap yok)."
secili terminal     && say "  · terminal: $VAULT/.claude/scripts/terminal-kur.sh, sonra rc dosyana: alias cc='zellij -l claude'"
secili bos-cekirdek && say "  · bos-cekirdek: python3 -m pip install --user psutil; bos-cekirdek --durum"
secili consensus    && say "  · consensus: CONSENSUS_API_KEY'i kabuk ortamına ekle"
say "Doğrulama: herhangi bir klasörde 'claude' aç, bir şey konuş, /exit; 2 dk içinde $VAULT/daily/$TODAY.md oluşmalı."
[ "$OK" = 1 ]
