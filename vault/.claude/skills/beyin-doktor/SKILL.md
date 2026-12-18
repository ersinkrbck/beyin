---
name: beyin-doktor
description: Beynin sağlık kontrolü. Hook'lar, script'ler, hafıza dosyaları, günlük loglar, derleme durumu ve vault hijyeni tek tabloda raporlanır. "beyin doktor", "doktor", "sağlık kontrolü", "beyin çalışıyor mu", "hafıza bozuk mu" dendiğinde veya bir hafıza mekanizmasının sessizce çalışmadığından şüphelenildiğinde kullan.
---
<!-- Kaynağı: avenoxbeyin 2.3.0 (MIT, © 2026 Avenox), Beyin için değiştirildi — bkz. NOTICE -->

# Beyin Doktoru

Bu skill beynin mekanik katmanını denetler: hook'lar tetikleniyor mu, script'ler çalışmış mı,
loglar tazeliğini koruyor mu, vault kirlenmiş mi. Amaç sessiz arızayı görünür yapmak.

## Nasıl çalışırsın

1. Vault kökünde (CLAUDE.md/AGENTS.md'nin bulunduğu klasör) çalış. Tüm yollar göreceli, mutlak yol yazma.
2. Aşağıdaki kontrolleri **Bash ile sırayla çalıştır**. Komutları olduğu gibi kullan, tahmin etme.
3. Her kontrolün çıktısını 🟢 / 🟡 / 🔴 olarak sınıfla.
4. Sonucu tek bir tabloda ver, her 🔴 için bir düzeltme satırı yaz.
5. En sonda tek cümlelik hüküm ver.

Kontroller salt okunurdur. Hiçbir şeyi kendiliğinden düzeltme, önce raporla, sonra kullanıcı
isterse düzelt.

Kurulu modüller `.claude/moduller.txt`'te (kur.sh yazar). 3b ve 3c yalnız `coklu-harness`, 17 ve 20 yalnız `vektor`,
18 yalnız `ruya` kuruluysa çalışır; kurulu değilse o satırı ⚪ "modül kurulu değil" diye yaz, hata sayma.

```bash
grep -v '^#' .claude/moduller.txt 2>/dev/null | tr '\n' ' '; echo
```

## Kanca düzeni globaldir

Kancalar `~/.claude/settings.json`'da `"{{VAULT_PATH}}/.claude/hooks/global-wrap.sh" <ad>` biçiminde tanımlı; vault
içindeki `.claude/settings.json` **bilerek boş** (`_beyin_note`). Kontroller global dosyaya bakar. Komutları **bash** ile
çalıştır. 6/7'de GNU `stat -c` önce denenir: GNU `stat -f` dosya sistemi bilgisi basıp 0 döndüğü için BSD sırası
Linux'ta yedeğe hiç düşmüyordu.

## Kontroller

### 1. Hook dosyaları var mı ve çalıştırılabilir mi

```bash
for h in session-start prompt-counter session-end pre-compact; do f=".claude/hooks/$h.sh"; if [ ! -f "$f" ]; then echo "$h: DOSYA YOK"; elif [ ! -x "$f" ]; then echo "$h: calistirilabilir degil"; else echo "$h: ok"; fi; done
```

🟢 dördü de `ok`. 🔴 eksik veya çalıştırılabilir değil.
Düzeltme: `chmod +x .claude/hooks/*.sh`, dosya yoksa depodan kopyala.

### 2. Hook'lar global settings.json içinde bağlı mı

```bash
for h in session-start prompt-counter session-end pre-compact yazma-bekci $(grep -qx vektor .claude/moduller.txt 2>/dev/null && echo recall); do grep -qF 'global-wrap.sh\" '"$h" ~/.claude/settings.json && echo "$h: bagli" || echo "$h: GLOBAL YOK"; done
```

🟢 hepsi bağlı (`recall` yalnız `vektor` kuruluysa listelenir). 🔴 ilk dördünden biri eksikse hafıza zinciri o olayda hiç çalışmıyor; `recall` eksikse açılış
dışında hafıza enjekte edilmiyor; `yazma-bekci` eksikse `daily/` ve `knowledge/` elle yazılabilir (#19).
Düzeltme: `~/.claude/settings.json` `hooks` bloğuna eksik olayı `"{{VAULT_PATH}}/.claude/hooks/global-wrap.sh" <ad>`
biçiminde ekle (vault `settings.json`'a değil, çift tetiklenir), sonra Claude Code'u yeniden başlat.

### 3. Özyineleme koruması her hook'ta var mı

```bash
for f in .claude/hooks/*.sh; do b=$(basename "$f" .sh); case $b in lib|global-wrap|panel-*) continue ;; esac; p=".claude/hooks/_${b//-/_}.py"; if grep -q 'BEYIN_INVOKED_BY' "$f" $( [ -f "$p" ] && echo "$p" ) 2>/dev/null; then echo "$b: guard var"; else echo "$b: GUARD YOK"; fi; done
```

🟢 hepsinde var. 🔴 eksik: guard'ı olmayan hafıza hook'u arka plan `claude -p` çağrısında (flush, compile, rüya)
tekrar tetiklenir ve sonsuz döngü riski doğar. Guard `.sh`'de ya da eşi `_<ad>.py`'de olabilir.
Bilerek guard'sız: `panel-*` (yalnız arayüz), `lib`/`global-wrap` (kendi başına hook değil).
Düzeltme: dosyanın shebang'inden hemen sonraki satıra `[ -n "${BEYIN_INVOKED_BY:-}" ] && exit 0` ekle.

### 3b. Codex router, skill ve kanca bağlantıları

```bash
test -L AGENTS.md && [ "$(readlink AGENTS.md)" = "CLAUDE.md" ] && echo "router: ortak" || echo "router: AYRI/YOK"; test -L .agents/skills && [ "$(readlink .agents/skills)" = "../.claude/skills" ] && echo "skills: ortak" || echo "skills: AYRI/YOK"; test -L .codex/hooks && [ "$(readlink .codex/hooks)" = "../.claude/hooks" ] && echo "hooks: ortak" || echo "hooks: AYRI/YOK"; python3 -c "import json,os;d=json.load(open('.codex/hooks.json')); w={'SessionStart':('session-start.sh',15),'UserPromptSubmit':('prompt-counter.sh',5),'PreCompact':('pre-compact.sh',10),'SessionEnd':('session-end.sh',3)}; print('codex:', 'ok' if all(sum(n in (h.get('command') or '') and os.path.isabs((h.get('command') or '').strip(chr(39)+chr(34))) and h.get('timeout')==t for m in d.get('hooks',{}).get(e,[]) for h in m.get('hooks',[]))==1 for e,(n,t) in w.items()) else 'BOZUK')" 2>/dev/null || echo "codex: BOZUK/YOK"
```

🟢 dört satır da ortak/ok. 🔴 ise Codex aynı motoru görmüyor veya göreli/eski bir komut okuyor.
Düzeltme: `python3 .claude/scripts/render_codex_hooks.py --vault "$PWD" --platform posix`, sonra
Codex içinde `/hooks` ekranından değişen proje kancalarını onayla. Güven hash'ini elle yazma.

### 3c. Antigravity kanca adaptörü

```bash
python3 -c "import json;d=json.load(open('.agents/hooks.json'));h=d.get('beyin',{});print('antigravity:', 'ok' if len(h.get('PreInvocation',[]))==1 and len(h.get('Stop',[]))==1 else 'BOZUK')" 2>/dev/null || echo "antigravity: BOZUK/YOK"
```

🟢 `ok`. 🔴 ise Antigravity son turu günlüğe taşımıyor.
Düzeltme: `python3 .claude/scripts/render_antigravity_hooks.py --vault "$PWD" --platform posix`.
Not: `BEYIN_DIS_ENJEKSIYON` (beyin.env) 1 değilse `PreInvocation` kayıtlı ama bilerek boş döner; Claude dışı
harness'e açılış bağlamı basılmaz, Codex de `session-start.sh` içinde yoldan tanınıp susturulur
(`[BEYIN-PATCH dis-enjeksiyon]`). Anahtar 0 iken agy/Codex'te hafıza bağlamı görünüyorsa bu bir hatadır.

### 3d. Açılış bütçesi ve sır taraması

```bash
o=$(printf '{"session_id":"doktor-%s"}' $$ | CLAUDE_PROJECT_DIR="$PWD" .claude/hooks/global-wrap.sh session-start | python3 -c 'import json,sys;c=json.load(sys.stdin)["hookSpecificOutput"]["additionalContext"];print(len(c.encode("utf-16-le"))//2, c.splitlines()[0])' 2>/dev/null); echo "açılış: ${o:-ÇIKTI YOK}"; python3 .claude/scripts/_sir_suzgec.py tara daily knowledge "🔮 850-Companion" | tail -1
```

🟢 açılış <10000 (UTF-16) ve ilk satır `[Hafıza: Kurallar]`; sır taraması `bulunan: 0 değer`. 🔴 açılış
≥10000 ise Claude Code bağlamı dosyaya taşır, model yalnız ~2 KB önizleme görür: kartı ya da Kurallar.md'yi
kısalt (eski kartlar için `python3 .claude/scripts/companion_arsiv.py`). Sır bulunduysa
`python3 .claude/scripts/_sir_suzgec.py maskele <dosya>`. `daily/` dosyasıysa derleyici hash'ini de güncelle
(`.state/compile-state.json` → `ingested`), yoksa yeniden derlenir.

### 4. python3 ve model CLI yolda mı

```bash
if command -v python3 >/dev/null 2>&1; then echo "python3: $(python3 -V 2>&1)"; else echo "python3: YOK"; fi; if command -v claude >/dev/null 2>&1; then echo "claude: var"; elif command -v agy >/dev/null 2>&1; then echo "agy: var"; else echo "model CLI: YOK"; fi
```

🟢 python3 ile `claude` veya `agy` var. 🔴 python3 yoksa motor hiç çalışmaz; iki model CLI da
yoksa arka plan özetleyici durur.
Düzeltme: python3 kur; kullandığın Claude Code veya Antigravity CLI'yi PATH'e ekle.

### 5. python3-missing işareti

```bash
if [ -f .claude/scripts/.state/python3-missing ]; then echo "isaret VAR, tarih: $(head -1 .claude/scripts/.state/python3-missing 2>/dev/null)"; else echo "isaret yok"; fi
```

🟢 işaret yok. 🔴 işaret var: hook'lar python3 bulamadığı için JSON kaçışını yapamamış.
Düzeltme: python3'ü kur, sonra dosyayı sil: `rm .claude/scripts/.state/python3-missing`.

### 6. Günlük log tazeliği

```bash
f=$(ls -t daily/*.md 2>/dev/null | head -1); if [ -z "$f" ]; then echo "daily: hic log yok"; else m=$(stat -c %Y "$f" 2>/dev/null || stat -f %m "$f"); n=$(date +%s); echo "daily: $f, $(( (n - m) / 3600 )) saat once yazildi"; fi
```

🟢 48 saatten yeni. 🟡 48 ile 96 saat arası. 🔴 96 saatten eski veya hiç log yok.
Düzeltme: oturum bitir ve yeniden başlat, sonra bu kontrolü tekrarla. Hâlâ boşsa 1, 2 ve 4
numaralı kontrollere dön, arıza flush zincirinde.

### 7. Derleme durumu

```bash
f=".claude/scripts/.state/compile-state.json"; if [ -f "$f" ]; then m=$(stat -c %Y "$f" 2>/dev/null || stat -f %m "$f"); n=$(date +%s); echo "state: $(( (n - m) / 3600 )) saat once guncellendi"; python3 -c "import json;d=json.load(open('.claude/scripts/.state/compile-state.json'));print('last_run:',d.get('last_run','yok'));print('last_status:',d.get('last_status','yok'));print('ingested:',len(d.get('ingested',{})),'log')" 2>/dev/null || echo "state dosyasi bozuk, JSON okunamadi"; else echo "compile: state dosyasi yok, henuz hic derleme calismadi"; fi
```

🟢 `last_run` 48 saatten yeni ve `last_status` `ok`. 🟡 state yok ama vault yeni kurulmuş veya
henüz akşam 18:00 olmamış. 🔴 `last_status` `fail:` ile başlıyor veya 48 saatten eski.
Düzeltme: elle bir tur çalıştır ve hatayı gör: `python3 .claude/scripts/compile.py --dry-run`,
sonra `python3 .claude/scripts/compile.py`.

### 8. Sağlık kayıtlarındaki son hata

```bash
python3 -c "
import json,time,datetime as d
try: h=json.load(open('.claude/scripts/.state/health.json'))
except FileNotFoundError: print('health: kayit yok'); raise SystemExit
ts=int(h.get('ts',0)); print('health:', h.get('component'), d.datetime.fromtimestamp(ts).strftime('%F %H:%M'), '%.0f saat once' % ((time.time()-ts)/3600)); print(' hata:', str(h.get('error',''))[:200]); print(' uyari:', str(h.get('warnings',''))[:200])"
```

`health.json` yalnız **son** kaydı tutar, geçmiş yok. 🟢 kayıt yok ya da 7 günden eski. 🟡 son 48 saatte tek kayıt:
geçici olabilir (örnek: sıkıştırma sonrası harness yeni oturum kimliğinin transkript yolunu verir ama transkript eski
dosyaya yazılmaya devam eder, flush `No such file` der; ya da Ollama o an kapalı); #17'deki Ollama yoklaması ve
#6 log tazeliğiyle çaprazla. 🔴 son 48 saatte kayıt **ve** #6 🟡/🔴 ya da #17 Ollama kapalı: zincir gerçekten kırık.
Düzeltme: `component` `flush` ise transkript veya claude CLI, `compile` ise model çağrısı sorunlu; hatayı okuduktan
sonra dosyayı silebilirsin, script yeniden yazar.

### 9. Bilgi indeksi büyüklüğü

```bash
if [ -f knowledge/index.md ]; then echo "index: $(wc -l < knowledge/index.md | tr -d ' ') satir"; else echo "index: DOSYA YOK"; fi
```

İndeks açılışa basılmaz (`session-start.sh`: "İndeks açılışa basılmaz"); model gerekince açar ya da `beyin ara`
kullanır. Bu yüzden satır sayısı bağlam bütçesi değil okunabilirlik sinyalidir.
🟢 1000 satır ve altı. 🟡 1000 üstü: tema başlıklarına göre grupla. 🔴 dosya yok: derleyici indeksi yeniden yazar
(`python3 .claude/scripts/compile.py`), yazmıyorsa #7'ye bak.

### 10. iCloud çakışma dosyaları (yalnız macOS; Linux'ta ⚪)

```bash
find . -name "* 2.*" -not -path "./.git/*" 2>/dev/null | head -20
```

🟢 çıktı boş. 🔴 çıktı var: iCloud aynı dosyanın iki kopyasını tutmuş, hafıza dosyalarının
bir kısmı yanlış kopyada olabilir.
Düzeltme: listelenen her dosyayı aslıyla karşılaştır (`diff "dosya.md" "dosya 2.md"`), gerekli
içeriği asıl dosyaya taşı, sonra çakışma kopyasını sil. Kullanıcıya sormadan silme.

### 11. Git deposu ve kaydedilmemiş değişiklik

```bash
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then echo "git: var, kaydedilmemis: $(git status --porcelain | wc -l | tr -d ' ') dosya"; else echo "git: REPO YOK"; fi
```

🟢 repo var ve kaydedilmemiş dosya 50'nin altında. 🟡 50 üstü birikmiş. 🔴 repo yok, yani
hafızanın geri alınabilir bir geçmişi yok.
Düzeltme: kullanıcıya söyle. Repo yoksa `git init` ve ilk commit, birikme varsa commit; ikisini de o ister.

### 12. Sürüm dosyası

```bash
if [ -f .beyin-version ]; then echo "surum: $(head -1 .beyin-version)"; else echo "surum: DOSYA YOK, v1 vault"; fi
```

🟢 `1.1.1` ya da üstü. 🟡 daha eski ya da dosya yok: yeni Beyin paketinin `kur.sh`'sini aynı
modüllerle çalıştır. Mevcut dosyaların üzerine yazmaz; farklı olanların yanına `.yeni` koyar, birleştirme
kullanıcının kararıdır.

### 13. Kurallar dosyası

```bash
if [ -f "🔮 850-Companion/Kurallar.md" ]; then echo "kurallar: var, $(wc -l < "🔮 850-Companion/Kurallar.md" | tr -d ' ') satir"; else echo "kurallar: YOK"; fi
```

🟢 var. 🟡 yok: kullanıcının düzeltmeleri kalıcı hale gelmiyor.
Düzeltme: depodaki tohum `Kurallar.md` dosyasını `🔮 850-Companion/` altına kopyala.

### 14. Çift etkin kanca (global + vault settings dosyaları)

```bash
python3 - <<'PYCHK'
import json, os, re
EV = ("SessionStart", "UserPromptSubmit", "SessionEnd", "PreCompact")
AD = ("session-start", "prompt-counter", "session-end", "pre-compact")
n = {e: 0 for e in EV}
for f in (os.path.expanduser("~/.claude/settings.json"), ".claude/settings.json", ".claude/settings.local.json"):
    try:
        d = json.load(open(f, encoding="utf-8"))
    except FileNotFoundError:
        continue
    except ValueError:
        print("%s: BOZUK JSON" % f); raise SystemExit(0)
    if not isinstance(d, dict):
        print("%s: JSON nesnesi degil" % f); continue
    for ev, ms in (d.get("hooks") or {}).items():
        if ev not in EV: continue
        for m in (ms or []):
            for h in (m.get("hooks") or []):
                c = h.get("command") or ""
                if any(re.search(r"(/%s\.sh\b|global-wrap\.sh\W+%s\b)" % (a, a), c) for a in AD):
                    n[ev] += 1
for e in EV:
    print("%s: %d" % (e, n[e]))
PYCHK
```

🟢 dört olayın da sayısı tam olarak `1`. 🔴 `2` veya fazlası: o olayda kancalar iki kez çalışıyor (her prompt iki kez
sayılır, her oturum sonunda iki flush). `0` ise o olay hiç bağlı değil (#2 ile aynı sonuç).
Düzeltme: vault `.claude/settings.json` / `settings.local.json` içindeki beyin kanca girdisini sil; tek bağlantı
global `~/.claude/settings.json`'da kalır. İlgisiz kancalara ve `env`, `permissions` gibi anahtarlara dokunma.

### 15. Vault içinde sır taşıyabilecek yedek artığı

```bash
find . -path ./.git -prune -o -type f \( -name "*.yedek" -o -name "*.yedek-*" -o -name "settings.local.json.*" -o -name "*.bak" -o -name "*.orig" \) ! -name "*.npz*" -size -2048k -exec python3 .claude/scripts/_sir_suzgec.py tara {} + 2>/dev/null; echo "---"; git ls-files 2>/dev/null | grep -E 'settings\.local\.json|\.yedek|\.env$' || echo "izlenen sirli dosya yok"
```

Yedeğin varlığı sorun değil (`.claude/scripts/.state/` ve `.claude/backups/` gitignore'da); sorun **sır değeri
taşıyan** yedek. `_sir_suzgec.py` dosya içeriğinde gerçek anahtar desenini arar (dizin verilirse yalnız `.md` tarar,
o yüzden dosyalar tek tek verilir); değeri basmaz, yalnız sayı ve yol yazar.
🟢 `bulunan: 0 değer` (ya da hiç yedek yok, çıktı boş) ve ikinci bölüm boş — `.claude/beyin.env` hariç: `.env$` desenine takılır ama sır taşımaz
(ayarlar; anahtarlar `settings.local.json`'da, gitignore). 🔴 değer bulundu: yedek vault içinde anahtar taşıyor;
ikinci bölümde bir şey çıktıysa sır zaten git tarafından izleniyor.
Düzeltme: yedeği vault dışına, kaynağının yanına taşı ve `chmod 600` ver; git
izliyorsa `git rm --cached <dosya>`, `.gitignore` kuralını doğrula ve sızmış anahtarı sağlayıcıdan **iptal edip
yenile**. Kabuk/ayar dosyası yedeğini baştan vault dışına al.

### 16. Grafik bütünlüğü (kırık bağlantı + yetim not)

```bash
python3 .claude/scripts/graf_kontrol.py
```

Hafıza düz bir dosya yığını değil **graf**: bir not ancak ona giden bir bağlantı varsa
bulunur. Yetim not diskte durur ama ajan ona ulaşmak için bütün vault'u taramak zorunda
kalır, yani ya token yakar ya bulamayıp uydurur. Kırık bağlantı ise haritada var olmayan
bir adresi gösterir. İkisini de başka hiçbir kontrol yakalamıyor.

🟢 kırık bağlantı 0. 🟡 kırık bağlantı 1–20. 🔴 kırık bağlantı 20 üstü.
Yetim sayısı tek başına 🔴 değildir: taslak, arşivlik ve tek seferlik notlar doğal olarak
yetimdir. Kanca tarafından her oturumda enjekte edilen çekirdek dosyalar tarayıcıda açıkça
muaf tutulur; kalan sonuçlar erişim kolaylığı için danışmanlık sinyalidir.
Düzeltme: `--tam` ile listeyi aç. Kırık bağlantı için ya hedef notu oluştur ya bağlantıyı
düzelt; hedef bilerek yoksa (belgede örnek olarak geçen `[[wikilink]]` gibi) dokunma.
Yetim not için ilgili üs nottan veya `Dashboard.md`'den bağlantı ver.

### 17. Vektör deposu ve gizlilik süzgeci

```bash
.venv-mem0/bin/python .claude/scripts/vektor_sync.py --status
curl -s -m3 localhost:11434/api/tags >/dev/null && echo "ollama: canli" || echo "ollama: CEVAP YOK"
```

`dosya · parça · private parça · güncellendi` satırı. Recall hook'u bu depodan besleniyor;
`private parça` sayısı 🔒/`visibility: private` ile işaretlenen ve **enjekte edilmeyen** parça
sayısıdır (bkz. `🛠️ 600-Arsenal/vektor.md` → Gizlilik).

🟢 `güncellendi` 48 saatten yeni ve venv var. 🟡 48 saatten eski (flush/compile sonrası senkron
tetiklenmemiş olabilir; `beyin sync` çalıştır). 🔴 venv yok, komut hata veriyor ya da `ollama: CEVAP YOK`
(`systemctl --user status ollama`; kapalıyken recall hook'u sessizce boş döner, flush senkronu #8'e hata yazar). Private sayısını bilgi olarak raporla; 0 hata değil.

### 18. Rüya turu (yalnız `ruya` modülü)

```bash
crontab -l 2>/dev/null | grep -v '^#' | grep -c 'ruya.py'
r=$(ls -t "🔮 850-Companion/Ruya/"*.md 2>/dev/null | head -1); echo "son rapor: ${r:-YOK}"; [ -n "$r" ] && grep -E '^(status|oneri|yoklama|zamanli):' "$r" | tr '\n' ' '; echo; tail -3 .claude/scripts/.state/ruya.log 2>/dev/null
python3 -c "import sys; sys.path.insert(0,'.claude/scripts'); import ruya; z=ruya.zamanli_tara(); print('zamanli (simdi)', len(z)); [print(' ', x[:150]) for x in z]"
```

🟢 cron satırı 1, son rapor 8 günden yeni (ya da log'da hata yok), `zamanli (simdi)` 0. 🟡 son rapor 8+ gün eski ya da
`zamanli` > 0 (crontab'da süresi dolmuş, uzun süredir durdurulmuş ya da logu hata veren iş). 🔴 cron satırı yok ya da
log'da `B aşaması hata`/`tüm paketler hatalı`. Bekleyen raporu bilgi olarak say; işlemek kullanıcının kararı.
Düzeltme: cron satırı `🛠️ 600-Arsenal/ruya.md`'de.

### 19. Yazma bekçisi

```bash
echo '{"tool_name":"Write","tool_input":{"file_path":"'"$PWD"'/daily/x.md"}}' | .claude/hooks/yazma-bekci.sh >/dev/null 2>&1; echo "daily: exit $?"
echo '{"tool_name":"Write","tool_input":{"file_path":"'"$PWD"'/x.md"}}' | .claude/hooks/yazma-bekci.sh >/dev/null 2>&1; echo "baska dosya: exit $?"
```

Kayıtlı olduğunu #2 söyler; bu kontrol çalıştığını sınar. 🟢 `2` ve `0`. 🔴 ilki `0`: `daily/`/`knowledge/` elle
yazılabilir ve derleyici çift derler. İkincisi `2` ise bekçi her yazmayı engelliyor.
Düzeltme: `python3 -m py_compile .claude/hooks/_yazma_bekci.py`.

### 20. BM25 indeksi ve arama modu (yalnız `vektor` modülü)

```bash
.venv-mem0/bin/python -c "import sys; sys.path.insert(0,'.claude/scripts'); import _vektor,_bm25; e,m=_vektor.load_store(); print('bm25', 'uyumlu' if _bm25.yukle(m) else 'YOK/ESKI', len(m))"
grep -E '^BEYIN_ARAMA=' .claude/beyin.env || echo "BEYIN_ARAMA: ayar yok (hook vektor)"; grep -E '^BEYIN_ARAMA_CLI=' .claude/beyin.env || echo "BEYIN_ARAMA_CLI: ayar yok (CLI hibrit)"
```

🟢 `uyumlu`. 🟡 `YOK/ESKI`: `beyin ara` yalnız vektöre düşer, hook etkilenmez; `beyin sync` kurar. Arama modu bilgi
satırıdır: varsayılan hook `vektor`, CLI `hibrit` (gerekçe `🛠️ 600-Arsenal/vektor.md`).

### 21. zsh ve eşleşmeyen glob

```bash
case "${SHELL:-}" in */zsh) CLAUDECODE=1 zsh -c '[[ -o nomatch ]] && echo "claude kabugu: nomatch acik" || echo "claude kabugu: nomatch kapali"' ;; *) echo "zsh degil" ;; esac
```

zsh kullanıyorsan Claude'un Bash aracı da zsh koşar; eşleşmeyen glob (`ls *.yok && ...`) komut zincirini yarıda keser.
🟢 `kapali` ya da zsh değil. 🟡 `acik`. Düzeltme: `~/.zshenv` sonuna `[[ -n $CLAUDECODE ]] && setopt nonomatch`; kendi
terminalin değişmez. `.zshenv` anahtar taşıyabilir, içeriğini basma.

## Rapor formatı

Tüm kontroller bittikten sonra tek tablo bas:

```
| Kontrol | Durum | Bulgu |
| --- | --- | --- |
| Hook dosyaları | 🟢 | dördü de yerinde ve çalıştırılabilir |
| Global kanca kaydı | 🟢 | hepsi bağlı |
| Codex bağlantıları | 🟢 | router, skill ve kanca store ortak; hooks.json mutlak |
| Antigravity bağlantıları | 🟢 | PreInvocation ve Stop adaptörü kayıtlı |
| Özyineleme koruması | 🟢 | hepsinde var |
| python3 ve model CLI | 🟢 | python3 3.11.6, agy var |
| python3-missing işareti | 🟢 | işaret yok |
| Günlük log tazeliği | 🟡 | son log 51 saat önce |
| Derleme durumu | 🔴 | last_status fail:timeout |
| Sağlık kayıtları | 🔴 | dün compile hatası |
| Bilgi indeksi | 🟢 | 42 satır |
| iCloud çakışmaları | ⚪ | Linux |
| Git | 🟢 | repo var, 3 dosya kaydedilmemiş |
| Sürüm | 🟢 | 1.1.1 |
| Kurallar | 🟢 | var, 24 satır |
| Çift etkin kanca | 🔴 | SessionEnd 2 kez bağlı |
| Sır yedeği artığı | 🟢 | temiz |
| Grafik bütünlüğü | 🟡 | 4 kırık bağlantı, 12 yetim not |
| Vektör deposu | 🟢 | 82 dosya, Ollama canlı |
| Rüya turu | ⚪ | modül kurulu değil |
| Yazma bekçisi | 🟢 | 2 / 0 |
| BM25 ve arama modu | 🟢 | uyumlu; hook vektor, CLI hibrit |
| zsh glob | 🟢 | zsh değil |
```

Tablodan sonra sadece 🔴 satırlar için "Düzeltme:" ile başlayan birer satır yaz, komutu da ver.
Sonra tek cümlelik hüküm: örneğin "Beyin ayakta ama derleyici iki gündür takılı, önce onu çöz."
Her şey yeşilse hüküm de kısa olsun: "Beyin sağlıklı, yapılacak bir şey yok."
