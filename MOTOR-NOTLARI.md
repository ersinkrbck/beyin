# Motor notları

Beyin'in motoru iki parçadır: oturum sonunda transkripti `daily/`'ye özetleyen `flush.py` ve akşamları
günlükleri `knowledge/`'a derleyen `compile.py`. Bu dosya, motorun özgün sürümünden (bkz. `NOTICE`) farklı
davranan noktaları listeler. Her biri kodda `[BEYIN-PATCH <etiket>]` diye işaretli; davranışın nerede
değiştiğini `grep -rn 'BEYIN-PATCH' .claude/` ile bulursun.

| Etiket | Dosya | Ne yapar | Neden |
|---|---|---|---|
| `origin` | `flush.py` | `_origin_line()`: daily girdisinin başına `**Proje:** ~/x · **Harness:** claude\|agy\|codex` satırı. Kaynak `BEYIN_SOURCE_PROJECT` env (global-wrap.sh) veya hook girdisindeki `cwd`; harness `BEYIN_HARNESS` env, yoksa `BEYIN_MODEL_RUNNER`/transcript yolundan | Hook'lar global; tüm projeler tek vault'a yazıyor, kaynak proje etiketi şart |
| `origin` | `antigravity_hooks.py` | `_workspace_for()`: flush hook girdisine `cwd` ekler (payload → conversation_summaries.db → history.jsonl) | Antigravity oturumları daily'de `Proje` etiketsiz düşüyordu |
| `agy-model` | `flush.py`, `compile.py` | `_agy_model_args()`: `BEYIN_AGY_MODEL` (compile'da önce `BEYIN_AGY_MODEL_COMPILE`) doluysa `agy`'ye `--model` geçer | `agy -p` varsayılan modeli kullanır; özet ve derleme modeli ayrı seçilebilsin |
| `runner-compile` | `compile.py` | `_run_model()`: `BEYIN_MODEL_RUNNER_COMPILE` doluysa derleme çalıştırıcısı onu kullanır | Headless `agy` dosya yazamıyor (izin auto-deny); özet Antigravity'de kalırken derleme `claude`'a alınabilsin |
| `sir` | `flush.py`, `compile.py`, `import-history.py` | `_sir_maskele()`: vault'a yazılmadan önce tanınan sırlar (API anahtarı, özel anahtar bloğu, URL içi parola, `parola=` biçimleri) `_sir_suzgec.py` ile maskelenir; süzgeç hata verirse metin olduğu gibi geçer | Transkript özetine ve içe aktarılan eski sohbetlere yapıştırılmış anahtarlar düşüyordu (bir vault'ta 3 sır bulundu) |
| `gizli-dizin` | `flush.py` | `_is_gizli()`: oturum `BEYIN_GIZLI_DIZINLER`'deki bir dizinde açıldıysa özet, çalıştırıcı ne olursa olsun `claude` ile yazılır | Gizlilik anlaşmalı işin transkripti başka sağlayıcıya gitmesin; liste boşsa etkisiz |
| `dis-enjeksiyon` | `session-start.sh`, `antigravity_hooks.py` | `BEYIN_DIS_ENJEKSIYON` 1 değilse açılış bağlamı yalnız Claude'a basılır; Codex `.codex/hooks` yolundan, Antigravity `PreInvocation`'da susturulur | Global hook her projede çalışıyor; Last-Session/Threads'teki kartlar başka sağlayıcıya taşınıyordu (bir kurulumda 58 enjeksiyonun 20'si) |
| `session-start-butce` | `session-start.sh` | Toplam 9.000 karakter tavanı; sıra Kurallar → bu projenin kartı (başlıktaki proje adıyla seçilir) → diğer 3 kart başlığı → Threads → Journal → günün logu; indeks basılmaz | Claude Code 10.000 karakteri aşan hook bağlamını dosyaya taşıyıp ~2 KB önizleme veriyor; Kurallar modele ulaşmıyordu |
| `karsilanmayan` | `beyin_ara.py` | Hatırlatma çıktısında sorudaki terimlerin ≥%60'ı kayıtlarda geçmiyorsa `[zayıf eşleşme …]` satırı | "Konu benzer ama cevap yok" durumu ayrılsın |
| `companion-arsiv` | `vektor_sync.py` | `🔮 850-Companion/Arşiv/*.md` de indekslenir | `companion_arsiv.py`'nin taşıdığı eski kartlar aranabilir kalsın |
| `bm25` | `_bm25.py`, `_vektor.py`, `beyin_ara.py`, `vektor_sync.py`, `recall_olc.py` | BM25 indeksi (`.state/bm25.npz`, senkron sonunda kurulur) ve vektörle birleşik sıralama (RRF). `BEYIN_ARAMA` (hook, varsayılan `vektor`), `BEYIN_ARAMA_CLI` (`beyin ara`, varsayılan `hibrit`), `BEYIN_BM25_ESIK` | İlk sonucun isabeti arttı, hook'ta kazanç çıkmadı (`vektor.md`) |
| `ruya` | `ruya.py`, `session-start.sh` | Haftalık öneri raporu; vault'ta açılan oturumda bekleyen rapor tek satır. `ruya-zamanli`: thread yoklaması ve crontab taraması LLM'siz, model düşse de rapor yazılır | Oturumlar arası tekrar eden düzeltme, bayat konu ve ölü cron satırı fark edilmiyordu |
| `yazma-bekci` | `yazma-bekci.sh`, `_yazma_bekci.py` | PreToolUse: `daily/` ve `knowledge/` altına Edit/Write'ı engeller (exit 2); `BEYIN_INVOKED_BY` muaf | Derleyici hash ile izliyor, elle düzenleme çift derletir |
| `yol-deseni` | `session-start.sh` | "Diskte bulunamayan" uyarısı yalnız `~/…` ve en az iki bileşenli mutlak yollara bakar | Sayılar ve slash komutları yanlış alarm veriyordu |
| `vektor-sync` | `flush.py`, `compile.py` | `_spawn_vektor_sync()`: daily yazıldıktan (flush) / knowledge promote edildikten (compile) sonra `.venv-mem0` ile `vektor_sync.py`'yi ayrık başlatır; venv yoksa hiç başlatmaz. Mantık `_vektor.spawn_sync()` | Vault → yerel vektör deposu senkronu otomatik olsun (`vektor` modülü kurulu değilse sessizce atlanır) |

Motor dışındaki parçalar Beyin için yazıldı: `global-wrap.sh` (global hook sarmalayıcısı), `beyin.env`,
`gecmis_takvim.py`, `import-history.py`, `_sir_suzgec.py` (+ testi), `companion_arsiv.py`,
`link-claude-memory.sh`, `kur.sh` ve `moduller/` altındaki her şey. Vault içindeki `.claude/settings.json`
bilerek boş: hook'lar `~/.claude/settings.json`'da, böylece hangi projede açılırsa açılsın oturum vault'a düşer.
