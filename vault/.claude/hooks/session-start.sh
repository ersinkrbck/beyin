#!/bin/bash
# Kaynağı: avenoxbeyin 2.3.0 (MIT, © 2026 Avenox), Beyin için değiştirildi — bkz. NOTICE
[ -n "${BEYIN_INVOKED_BY:-}" ] && exit 0
# Inject relational memory (rules, this project's last-session card, threads, journal) at session start.

# [BEYIN-PATCH dis-enjeksiyon] Varsayılan: açılış bağlamı yalnız Claude'a basılır. Last-Session/Threads gizli
# proje kartı taşıyabilir ve global hook her projede açılan Codex/Antigravity oturumuna da çalışır; bir kurulumda
# bu yoldan kartlar başka sağlayıcıya gitti. beyin.env'de BEYIN_DIS_ENJEKSIYON=1 eski davranışı açar.
# Codex hook'ları bu dosyayı .codex/hooks -> .claude/hooks symlink'i üzerinden çağırır ve beyin.env yüklemez;
# anahtar bu yüzden dosyadan da okunur, harness de yoldan tanınır.
if [ -z "${BEYIN_DIS_ENJEKSIYON:-}" ]; then
  BEYIN_ENV_FILE="$(CDPATH= cd "$(dirname "$0")" 2>/dev/null && pwd -P)/../beyin.env"  # -P: .codex/hooks symlink'i çözülür
  [ -f "$BEYIN_ENV_FILE" ] && BEYIN_DIS_ENJEKSIYON=$(sed -n 's/^BEYIN_DIS_ENJEKSIYON=\([0-9]*\).*/\1/p' "$BEYIN_ENV_FILE" | tail -n 1)
fi
if [ "${BEYIN_DIS_ENJEKSIYON:-0}" != 1 ]; then
  case "${BEYIN_HARNESS:-claude}" in claude) ;; *) exit 0 ;; esac
  case "$0" in */.codex/*|.codex/*) exit 0 ;; esac
fi

BEYIN_HOOK_DIR=$(CDPATH= cd "$(dirname "$0")" 2>/dev/null && pwd)
. "$BEYIN_HOOK_DIR/lib.sh" 2>/dev/null || exit 0

BEYIN_MEMORY_DIR="$BEYIN_PROJECT_DIR/🔮 850-Companion"
mkdir -p "$BEYIN_STATE_DIR" 2>/dev/null || :
beyin_cleanup_session_state

BEYIN_SESSION_KEY=$(beyin_session_key 2>/dev/null || :)
if [ -n "$BEYIN_SESSION_KEY" ]; then
  BEYIN_SESSION_START_FILE="$BEYIN_STATE_DIR/session_start_time.$BEYIN_SESSION_KEY"
  BEYIN_PROMPT_COUNT_FILE="$BEYIN_STATE_DIR/prompt_count.$BEYIN_SESSION_KEY"
  date '+%s' > "$BEYIN_SESSION_START_FILE" 2>/dev/null || :
  printf '%s\n' 0 > "$BEYIN_PROMPT_COUNT_FILE" 2>/dev/null || :
fi

# [BEYIN-PATCH session-start-butce] Claude Code 10.000 karakteri aşan hook bağlamını dosyaya taşıyıp modele
# ~2 KB önizleme veriyor (bir kurulumda ölçüldü: 256 oturumun 238'i). Toplam 9.000'de tutulur;
# emoji UTF-16'da iki birim sayıldığı için pay bırakıldı. Sıra: Kurallar → bu projenin kartı → diğer
# kart başlıkları → Threads → Journal → günün logu. İndeks basılmaz, tek satır işaret kalır.
BEYIN_TOTAL_CAP=9000

# Kaynak projenin anahtarı: vault içi → vault klasörünün adı; git deposunda → deponun kök dizin adı (alt dizinde
# açılan oturum da projesini bulsun); başka yer → dizin adı.
BEYIN_SRC=${BEYIN_SOURCE_PROJECT:-$BEYIN_PROJECT_DIR}
case "$BEYIN_SRC" in
  "$BEYIN_PROJECT_DIR"|"$BEYIN_PROJECT_DIR"/*) BEYIN_PROJECT_KEY=$(basename "$BEYIN_PROJECT_DIR" 2>/dev/null || :) ;;
  "$HOME"|/) BEYIN_PROJECT_KEY="" ;;
  *)
    BEYIN_GIT_TOP=$(git -C "$BEYIN_SRC" rev-parse --show-toplevel 2>/dev/null || :)
    BEYIN_PROJECT_KEY=$(basename "${BEYIN_GIT_TOP:-$BEYIN_SRC}" 2>/dev/null || :)
    ;;
esac
BEYIN_PROJECT_KEY=$(printf '%s' "$BEYIN_PROJECT_KEY" | tr -d '[:space:]' | awk '{ print tolower($0) }')

# Last-Session kartları: `## Session:` ile başlar, `## Previous` başlığında biter. Bu projenin adını
# başlığında taşıyan en yeni kart seçilir; yoksa en yeni kart. mode=card kartı, mode=others diğer en yeni
# üç kartın başlığını basar. Bir kurulumda ölçüldü: paralel oturumlarda 98 oturumun yalnız 16'sında üstteki
# kart oturumun kendi projesine aitti.
beyin_last_session() {
  awk -v key="$BEYIN_PROJECT_KEY" -v mode="$1" '
    function norm(s) { s = tolower(s); gsub(/[[:space:]]/, "", s); return s }
    /^## Previous/ { exit }
    /^## Session:/ { n++; hdr[n] = $0; body[n] = $0 "\n"; next }
    n { body[n] = body[n] $0 "\n" }
    END {
      pick = 0
      if (key != "") for (i = 1; i <= n; i++) if (index(norm(hdr[i]), key)) { pick = i; break }
      matched = (pick > 0)
      if (!pick && n) pick = 1
      if (mode == "card") { if (pick) printf "%s", body[pick] }
      else if (mode == "matched") { print matched }
      else {
        shown = 0
        for (i = 1; i <= n && shown < 3; i++) {
          if (i == pick) continue
          h = hdr[i]; sub(/^## Session:[[:space:]]*/, "", h)
          print "- " h; shown++
        }
      }
    }
  ' "$BEYIN_MEMORY_DIR/Last-Session.md" 2>/dev/null
}

BEYIN_LAST_SESSION=""
BEYIN_OTHER_CARDS=""
BEYIN_CARD_MATCHED=0
if [ -f "$BEYIN_MEMORY_DIR/Last-Session.md" ]; then
  BEYIN_LAST_SESSION=$(beyin_last_session card)
  BEYIN_OTHER_CARDS=$(beyin_last_session others)
  BEYIN_CARD_MATCHED=$(beyin_last_session matched)
fi

# Son oturumda anılan `~/...` ve mutlak yollar diskte var mı?
# Proje-göreli yollar (case/x.md) kasten atlanır: hangi projeye göre olduğu bilinmiyor, yanlış alarm verir.
# [BEYIN-PATCH yol-deseni] `/9.43` (sayı) ve `/kayit` (slash komutu) yol sanılmasın: mutlak yol harfle başlar ve
# en az iki bileşen taşır.
BEYIN_MISSING_REFS=""
if [ -n "$BEYIN_LAST_SESSION" ]; then
  BEYIN_REF_COUNT=0
  while IFS= read -r BEYIN_REF; do
    [ -n "$BEYIN_REF" ] || continue
    case "$BEYIN_REF" in
      "~/"*) BEYIN_REF_PATH="$HOME/${BEYIN_REF#\~/}" ;;
      /*) BEYIN_REF_PATH=$BEYIN_REF ;;
      *) continue ;;
    esac
    BEYIN_REF_PATH=${BEYIN_REF_PATH%/}
    [ -e "$BEYIN_REF_PATH" ] && continue
    BEYIN_REF_COUNT=$((BEYIN_REF_COUNT + 1))
    [ "$BEYIN_REF_COUNT" -le 5 ] || break
    BEYIN_MISSING_REFS="${BEYIN_MISSING_REFS:+$BEYIN_MISSING_REFS, }$BEYIN_REF"
  done <<EOF_REFS
$(printf '%s\n' "$BEYIN_LAST_SESSION" | grep -oE '`(~/[^` ]*|/[A-Za-z][^/` ]*/[^` ]*)`' 2>/dev/null | tr -d '`' | sort -u)
EOF_REFS
  [ -n "$BEYIN_MISSING_REFS" ] && BEYIN_MISSING_REFS="⚠ Son oturumda anılan ama diskte bulunamayan: $BEYIN_MISSING_REFS"
fi

# [BEYIN-PATCH ruya] Bekleyen rüya raporu (ruya modülü, haftalık): yalnız vault'ta açılan oturumda tek satır.
BEYIN_RUYA=""
BEYIN_RUYA_DIR="$BEYIN_MEMORY_DIR/Ruya"
case "$BEYIN_SRC" in "$BEYIN_PROJECT_DIR"|"$BEYIN_PROJECT_DIR"/*) ;; *) BEYIN_RUYA_DIR="" ;; esac
if [ -n "$BEYIN_RUYA_DIR" ] && [ -d "$BEYIN_RUYA_DIR" ]; then
  BEYIN_RUYA_FILE=$(grep -l '^status: bekliyor' "$BEYIN_RUYA_DIR"/*.md 2>/dev/null | sort | tail -n 1)
  if [ -n "$BEYIN_RUYA_FILE" ]; then
    BEYIN_RUYA_N=$(sed -n 's/^oneri: //p' "$BEYIN_RUYA_FILE" 2>/dev/null | head -n 1)
    BEYIN_RUYA_Y=$(sed -n 's/^yoklama: //p' "$BEYIN_RUYA_FILE" 2>/dev/null | head -n 1)
    BEYIN_RUYA_Z=$(sed -n 's/^zamanli: //p' "$BEYIN_RUYA_FILE" 2>/dev/null | head -n 1)
    BEYIN_RUYA_EK=""  # sıfır olan alan yazılmaz
    case "$BEYIN_RUYA_Y" in ''|0) ;; *) BEYIN_RUYA_EK="${BEYIN_RUYA_EK}, ${BEYIN_RUYA_Y} thread yoklaması" ;; esac
    case "$BEYIN_RUYA_Z" in ''|0) ;; *) BEYIN_RUYA_EK="${BEYIN_RUYA_EK}, ${BEYIN_RUYA_Z} zamanlanmış iş" ;; esac
    BEYIN_RUYA="[Rüya] Bekleyen rüya raporu: 🔮 850-Companion/Ruya/$(basename "$BEYIN_RUYA_FILE"), ${BEYIN_RUYA_N:-?} öneri${BEYIN_RUYA_EK}. Kullanıcı \"rüya raporunu işle\" derse protokol Kurallar.md'de; kendiliğinden işleme."
  fi
fi

BEYIN_THREADS=""
if [ -f "$BEYIN_MEMORY_DIR/Threads.md" ]; then
  BEYIN_THREADS=$(sed -n '/^## Active/,/^## Closed/p' "$BEYIN_MEMORY_DIR/Threads.md" 2>/dev/null \
    | grep -E '^### |^\*\*Status:\*\*' 2>/dev/null \
    | sed -n '1,12p')
fi

# Kurallar: frontmatter atlanır, gövdenin ilk 60 satırı.
BEYIN_RULES=""
if [ -f "$BEYIN_MEMORY_DIR/Kurallar.md" ]; then
  BEYIN_RULES=$(awk '
    NR == 1 && /^---$/ { fm = 1; next }
    fm && /^---$/ { fm = 0; next }
    !fm { print }
  ' "$BEYIN_MEMORY_DIR/Kurallar.md" 2>/dev/null | sed -n '1,60p')
fi

BEYIN_JOURNAL=""
if [ -f "$BEYIN_MEMORY_DIR/Journal.md" ]; then
  BEYIN_JOURNAL_LINE=$(grep -n '^## ' "$BEYIN_MEMORY_DIR/Journal.md" 2>/dev/null \
    | tail -n 1 | cut -d: -f1)
  case "$BEYIN_JOURNAL_LINE" in
    ''|*[!0-9]*) ;;
    *)
      BEYIN_JOURNAL_END=$((BEYIN_JOURNAL_LINE + 9))
      BEYIN_JOURNAL=$(sed -n "${BEYIN_JOURNAL_LINE},${BEYIN_JOURNAL_END}p" \
        "$BEYIN_MEMORY_DIR/Journal.md" 2>/dev/null)
      ;;
  esac
fi

BEYIN_DAILY=""
BEYIN_TODAY=$(date '+%Y-%m-%d' 2>/dev/null || :)
BEYIN_DAILY_FILE=""
if [ -n "$BEYIN_TODAY" ] && [ -f "$BEYIN_PROJECT_DIR/daily/$BEYIN_TODAY.md" ]; then
  BEYIN_DAILY_FILE="$BEYIN_PROJECT_DIR/daily/$BEYIN_TODAY.md"
else
  BEYIN_YESTERDAY=$(beyin_yesterday)
  if [ -n "$BEYIN_YESTERDAY" ] && [ -f "$BEYIN_PROJECT_DIR/daily/$BEYIN_YESTERDAY.md" ]; then
    BEYIN_DAILY_FILE="$BEYIN_PROJECT_DIR/daily/$BEYIN_YESTERDAY.md"
  fi
fi
[ -n "$BEYIN_DAILY_FILE" ] && BEYIN_DAILY=$(tail -n 25 "$BEYIN_DAILY_FILE" 2>/dev/null)

BEYIN_NL='
'
BEYIN_REFLECTION=""
for BEYIN_REFLECTION_FILE in \
  "$BEYIN_STATE_DIR/needs_reflection" \
  "$BEYIN_STATE_DIR"/needs_reflection.*
do
  [ -f "$BEYIN_REFLECTION_FILE" ] || continue
  BEYIN_REFLECTION_DETAIL=$(sed -n '1p' "$BEYIN_REFLECTION_FILE" 2>/dev/null || :)
  if [ -n "$BEYIN_REFLECTION_DETAIL" ]; then
    [ -n "$BEYIN_REFLECTION" ] && BEYIN_REFLECTION="${BEYIN_REFLECTION}${BEYIN_NL}"
    BEYIN_REFLECTION="${BEYIN_REFLECTION}⚠️ Önceki oturum hafıza güncellemeden bitti: ${BEYIN_REFLECTION_DETAIL}. Anlamlı bir şey olduysa 🔮 850-Companion dosyalarını güncelle."
  fi
  rm -f "$BEYIN_REFLECTION_FILE" 2>/dev/null || :
done

# Bölüm tavanları (kırpma notu dahil, karakter).
beyin_cap_section() {
  BEYIN_CAP_VALUE=$1
  BEYIN_CAP_LIMIT=$2
  BEYIN_CAP_NOTE=$3
  if [ "${#BEYIN_CAP_VALUE}" -le "$BEYIN_CAP_LIMIT" ]; then
    printf '%s' "$BEYIN_CAP_VALUE"
    return 0
  fi

  BEYIN_CAP_KEEP=$((BEYIN_CAP_LIMIT - ${#BEYIN_CAP_NOTE} - 1))
  [ "$BEYIN_CAP_KEEP" -gt 0 ] || BEYIN_CAP_KEEP=0
  printf '%s\n%s' "${BEYIN_CAP_VALUE:0:$BEYIN_CAP_KEEP}" "$BEYIN_CAP_NOTE"
}

BEYIN_REFLECTION=$(beyin_cap_section "$BEYIN_REFLECTION" 600 '[not: hafıza uyarıları kırpıldı]')
BEYIN_RULES=$(beyin_cap_section "$BEYIN_RULES" 4000 \
  '[not: kurallar 4.000 karakterde kırpıldı; Kurallar.md kısaltılmalı, beyin-doktor çalıştır]')
BEYIN_LAST_SESSION=$(beyin_cap_section "$BEYIN_LAST_SESSION" 3000 \
  '[not: kart 3.000 karakterde kırpıldı, devamı 🔮 850-Companion/Last-Session.md]')
BEYIN_MISSING_REFS=$(beyin_cap_section "$BEYIN_MISSING_REFS" 300 '…')
BEYIN_OTHER_CARDS=$(beyin_cap_section "$BEYIN_OTHER_CARDS" 600 '…')
BEYIN_THREADS=$(beyin_cap_section "$BEYIN_THREADS" 1500 '[not: aktif konular kırpıldı, Threads.md]')
BEYIN_JOURNAL=$(beyin_cap_section "$BEYIN_JOURNAL" 800 '[not: Journal kırpıldı]')
if [ "${#BEYIN_DAILY}" -gt 800 ]; then
  BEYIN_DAILY="…${BEYIN_DAILY:$(( ${#BEYIN_DAILY} - 799 ))}"
fi

if [ "$BEYIN_CARD_MATCHED" = 1 ]; then
  BEYIN_LAST_SESSION_HEAD="[Hafıza: Son Oturum — bu projenin ($BEYIN_PROJECT_KEY) en yeni kartı; önceki ajanın kendi özeti, iddia, bağımsız doğrulanmadı. Karar vermeden önce anılan dosyayı/ölçümü aç]"
else
  BEYIN_LAST_SESSION_HEAD="[Hafıza: Son Oturum — bu projeye ait kart yok, vault'un en yeni kartı; önceki ajanın kendi özeti, iddia, bağımsız doğrulanmadı]"
fi
BEYIN_INDEX_POINTER='[Bilgi Tabanı] İndeks açılışa basılmaz; gerekirse knowledge/index.md aç ya da `beyin ara "<soru>"`.'
BEYIN_CLOSING='[Hafıza] Süreklilik senin sorumluluğun. Bu kullanıcı için kim olduğunu anlamak üzere 🔮 850-Companion/Core.md dosyasını oku.
Hafıza protokolü zorunludur.'
BEYIN_CAP_DIAGNOSTIC='Beyin uyarısı: Oturum başlangıç bağlamı 9.000 karakter sınırına sığmadı. Kurallar.md ve kart boyutlarını kontrol etmek için beyin-doktor çalıştır.'

beyin_build_context() {
  BEYIN_CONTEXT=""
  [ -n "$BEYIN_REFLECTION" ] && BEYIN_CONTEXT="${BEYIN_CONTEXT}${BEYIN_REFLECTION}${BEYIN_NL}${BEYIN_NL}"
  [ -n "$BEYIN_RULES" ] && BEYIN_CONTEXT="${BEYIN_CONTEXT}[Hafıza: Kurallar]${BEYIN_NL}${BEYIN_RULES}${BEYIN_NL}${BEYIN_NL}"
  [ -n "$BEYIN_RUYA" ] && BEYIN_CONTEXT="${BEYIN_CONTEXT}${BEYIN_RUYA}${BEYIN_NL}${BEYIN_NL}"
  [ -n "$BEYIN_LAST_SESSION" ] && BEYIN_CONTEXT="${BEYIN_CONTEXT}${BEYIN_LAST_SESSION_HEAD}${BEYIN_NL}${BEYIN_LAST_SESSION}${BEYIN_NL}${BEYIN_MISSING_REFS:+$BEYIN_MISSING_REFS$BEYIN_NL}${BEYIN_NL}"
  [ -n "$BEYIN_OTHER_CARDS" ] && BEYIN_CONTEXT="${BEYIN_CONTEXT}[Hafıza: Diğer son oturumlar — yalnız başlık, ayrıntı Last-Session.md]${BEYIN_NL}${BEYIN_OTHER_CARDS}${BEYIN_NL}${BEYIN_NL}"
  [ -n "$BEYIN_THREADS" ] && BEYIN_CONTEXT="${BEYIN_CONTEXT}[Hafıza: Aktif Konular]${BEYIN_NL}${BEYIN_THREADS}${BEYIN_NL}${BEYIN_NL}"
  [ -n "$BEYIN_JOURNAL" ] && BEYIN_CONTEXT="${BEYIN_CONTEXT}[Hafıza: Son Journal]${BEYIN_NL}${BEYIN_JOURNAL}${BEYIN_NL}${BEYIN_NL}"
  [ -n "$BEYIN_DAILY" ] && BEYIN_CONTEXT="${BEYIN_CONTEXT}[Bugünün Logu — son satırlar]${BEYIN_NL}${BEYIN_DAILY}${BEYIN_NL}${BEYIN_NL}"
  BEYIN_CONTEXT="${BEYIN_CONTEXT}${BEYIN_INDEX_POINTER}${BEYIN_NL}${BEYIN_CLOSING}"
}

# Aşımda kırpma sırası: günün logu → Journal → diğer başlıklar → Threads → kart. Kurallar kırpılmaz.
beyin_build_context
for BEYIN_DROP in DAILY JOURNAL OTHER_CARDS THREADS LAST_SESSION; do
  [ "${#BEYIN_CONTEXT}" -le "$BEYIN_TOTAL_CAP" ] && break
  BEYIN_OVER=$(( ${#BEYIN_CONTEXT} - BEYIN_TOTAL_CAP ))
  eval "BEYIN_DROP_VALUE=\$BEYIN_$BEYIN_DROP"
  [ -n "$BEYIN_DROP_VALUE" ] || continue
  if [ "$BEYIN_OVER" -ge "$(( ${#BEYIN_DROP_VALUE} - 2 ))" ]; then
    BEYIN_DROP_VALUE=""
  elif [ "$BEYIN_DROP" = DAILY ]; then
    # Günün logunda en yeni satırlar sonda: baştan kes (plan denetimi bulgusu).
    BEYIN_DROP_VALUE="…${BEYIN_DROP_VALUE:$(( BEYIN_OVER + 1 ))}"
  else
    BEYIN_DROP_VALUE="${BEYIN_DROP_VALUE:0:$(( ${#BEYIN_DROP_VALUE} - BEYIN_OVER - 2 ))}"$'\n'"…"
  fi
  eval "BEYIN_$BEYIN_DROP=\$BEYIN_DROP_VALUE"
  beyin_build_context
done

if [ "${#BEYIN_CONTEXT}" -gt "$BEYIN_TOTAL_CAP" ]; then
  BEYIN_CONTEXT=$BEYIN_CAP_DIAGNOSTIC
fi

[ -n "$BEYIN_CONTEXT" ] && beyin_emit SessionStart "$BEYIN_CONTEXT"

# The evening compile is triggered from SessionEnd, which means a day whose last
# session closes before 18:00 never reaches it and its log sits uncompiled. Fire
# the catch-up pass here, detached and after the context is already emitted so it
# can neither delay the session nor corrupt the hook's JSON on stdout. flush.py
# decides whether anything is actually due; the call is cheap when it is not.
if command -v python3 >/dev/null 2>&1; then
  nohup python3 "$BEYIN_PROJECT_DIR/.claude/scripts/flush.py" \
    --maybe-compile >/dev/null 2>&1 &
fi

exit 0
