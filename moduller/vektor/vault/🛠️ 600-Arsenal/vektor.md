---
title: Yerel vektör hafıza — beyin ara / beyin sync
created: {{TODAY}}
modified: {{TODAY}}
type: tool
status: active
tags: [vektor, ollama, hafıza, arama, gizlilik]
---
# Yerel vektör hafıza

Vault'un üstünde anlamsal arama katmanı. **Hiçbir veri ağa çıkmaz**: embedding Ollama
(`127.0.0.1:11434`, `nomic-embed-text`), depo `.claude/scripts/.state/vektor.npz`. (Bu katmanın ilk
sürümü mem0 cloud'a gidiyordu; gizlilik gerekçesiyle 2026-09-14'te tamamen yerelleşti. Klasör adı
`.venv-mem0` o dönemden kaldı.)

## Ne dizinlenir, ne dizinlenmez

| Dizinlenir (verbatim parça) | Dizinlenmez (`EXCLUDE`, `vektor_sync.py` başında) |
|---|---|
| `knowledge/concepts/*.md` | `🔐 400-Vault/` (finans) |
| `daily/YYYY-MM-DD.md` (**`import-*` hariç**) | `💪 700-Body/` (sağlık) |
| `🔮 850-Companion/{Last-Session,Threads,Journal,Kurallar}.md` | `📥 000-Inbox/`, `.claude/`, `.obsidian/` |

Parçalar `##`/`###` başlık bazlı, ≤1500 karakter, < 300 karakterlik bölümler öncekine birleşir,
`## Kaynaklar` atlanır, başında `[kaynak/yol]`. Olgu çıkarımı yapılmaz (derleyici zaten yapıyor).
Gömme nomic görev önekleriyle (`search_document:` / `search_query:`, `_vektor.embed(kind=…)`).

### Gizlilik: `visibility: private` ve 🔒

Otomatik hatırlatmadan (recall hook) çıkarmak için iki seviye; ikisi de **dizinlenir**, parçanın
meta'sında `visibility: private` taşır:

| Seviye | Nasıl | Nerede işe yarar |
|---|---|---|
| Dosya | Frontmatter `visibility: private` | Companion dışı tek konulu notlar (`📋 Templates/Note.md` alanı var, varsayılan `internal`) |
| Bölüm | `##`/`###` başlığında `🔒`; `##` gizliyse altındaki `###`'ler de | Journal/Threads gibi tek dosyada çok konu |

Ne yapar: `recall.sh` bu parçaları **hiç** enjekte etmez; `beyin ara` CLI gösterir, satırı `🔒` ile
işaretler (`--gizli-yok` hook davranışı). `beyin sync --status` `private parça: N` verir. Harness'e göre
istisna yok. Ne yapmaz: dosyayı okumayı engellemez, `EXCLUDE`'un yerine geçmez (finans/sağlık orada
kalır); `daily/`/`knowledge/` makine yazar, oraya elle 🔒 konmaz — gerekirse `EXCLUDE`. Ölçüm: test bölümü CLI'da 0,74 ile ilk sırada, hook'ta yok, diğer
skorlar değişmedi (süzgeç skorlamadan sonra).

## Komutlar

| Komut | Ne yapar |
|---|---|
| `beyin ara "<soru>" [-n 5] [--threshold 0.70]` | Hibrit arama (vektör + BM25): `skor · kaynak · özet`, kaynak başına en iyi parça. Ollama/depo yoksa otomatik `grep` fallback |
| `beyin ara --rg "<metin>"` | Sadece metin araması (knowledge → Companion → … → daily sırasıyla) |
| `beyin ara --gizli-yok "<soru>"` | 🔒 parçaları gizle (hook ne görüyorsa o) |
| `beyin sync --dry-run` | Ne dizinlenecek, kaç parça |
| `beyin sync` | Değişen dosyaları yeniden göm, silinenleri at (sha bazlı, `.state/vektor_sync.json`) |
| `beyin sync --full` | Depoyu sıfırdan kur |
| `beyin sync --status` | Dosya/parça/private parça sayısı, son güncelleme |

## Otomatik akış

- **Prompt anında:** `hooks/recall.sh` (global `UserPromptSubmit`, timeout 6 s). Prompt ≥ 25
  karakter ve `/` ile başlamıyorsa depoda arar, eşik üstü sonuçları `[Hafıza: beyin]` bloğu olarak
  bağlama enjekte eder. İç zaman aşımı 4 s; Ollama/depo yoksa sessiz. Sadece Claude harness'i.
- **Oturum sonu / derleme sonu:** `flush.py` daily'yi yazınca ve `compile.py` knowledge'ı
  güncelleyince `vektor_sync.py` ayrık başlar (`[BEYIN-PATCH vektor-sync]`).
- **Ollama servisi:** `~/.config/systemd/user/ollama.service` (örnek: `ollama.service.example`) —
  `OLLAMA_KEEP_ALIVE=-1`, açılışta `scripts/ollama-isit.sh` modeli belleğe alır (soğuk yükleme
  hook'un 4 s'sinden uzun). `systemctl --user status|restart ollama`.

## Özet için yerel LLM? (ölçüldü, elendi)

Bir makinede (2026-09-14, 14 937 karakterlik transkript): haiku 26,4 s, 9 somut sayı; yerel
qwen2.5-coder 7B 88,5 s, 0 sayı, 3 tekrar. Özet abonelikli CLI'da kalır.

## Hibrit arama: BM25 (hook'ta kapalı, `beyin ara`'da açık)

Vektör araması anlamı, BM25 birebir terimi yakalar; iki sıralama RRF (k=60) ile birleşir. Bir makinede ölçüldü
(4257 parça, ilk 3 sonuç, `recall_olc.py --yontem vektor|hibrit`):

| | dev hit@1 | dev hit@3 | dev MRR | holdout hit@3 |
|---|---|---|---|---|
| vektör | 10/20 | 14/20 | 0.583 | 10/10 |
| hibrit | **15/20** | 15/20 | **0.796** | 10/10 |

- **Hook'ta kapalı:** hook üç sonucu birden enjekte ettiği için sıra önemsiz. Kapı eşikleriyle (kosinüs 0.70, bm25n 0.35)
  dev 14 → 15, holdout 10 → 9 oldu; kazanç yok. Açmak için `BEYIN_ARAMA=hibrit`.
- **CLI'da açık:** orada ilk sonuca bakılır ve ilk sonucun isabeti 10 → 15/20 arttı. Doğru not eşiğin altında kalabilir;
  görmek için `--threshold 0.6`.
- Süre: hook 1249 → 1282 ms (10 sorgu ortalaması). Parçaların başına başlık yolu eklemek denendi, iki yöntemi de
  kötüleştirdi, alınmadı.
- İndeks `.state/bm25.npz`, her senkronun sonunda kurulur; yoksa ya da depoyla tutmuyorsa arama yalnız vektörle sürer.

## Kurulum

- Python: `{{VAULT_PATH}}/.venv-mem0` (adı tarihsel; içinde `numpy`, `httpx`). `python3-venv`
  paketi yoksa: `python3 -m venv --without-pip` + `get-pip.py` (bkz. `beyin.md` PHASE 8).
- Ollama: `~/.local/bin/ollama` (root'suz, 0.30.x doğrulandı), model `nomic-embed-text`
  (274 MB, 768 boyut): `ollama pull nomic-embed-text`.
- Ayarlar `.claude/beyin.env`: `BEYIN_RECALL` (1/0), `BEYIN_TOPK`, `BEYIN_EMBED_MODEL`,
  `BEYIN_VEKTOR_THRESHOLD`. İsteğe bağlı, dosyada yoksa varsayılan geçerli: `BEYIN_ARAMA` (hook; `vektor`|`hibrit`,
  varsayılan `vektor`), `BEYIN_ARAMA_CLI` (`beyin ara`; varsayılan `hibrit`), `BEYIN_BM25_ESIK` (varsayılan 0.35).

## Bozulursa

- `beyin ara` hep `rg` diyorsa: `systemctl --user status ollama`; `curl 127.0.0.1:11434/api/ps`
  modeli listelemeli. `.claude/scripts/.state/health.json` → `component: beyin_ara|vektor_sync`.
- Hook bağlama hiçbir şey basmıyorsa: `BEYIN_RECALL=1` mi, eşik çok mu yüksek (`--threshold 0.65`
  ile elle dene), 4 s'yi aşıyor mu (`time beyin ara "..."`).
- Depo şüpheli: `beyin sync --full`.
- Model değiştirilirse (`BEYIN_EMBED_MODEL`) depo uyumsuz olur: `beyin sync --full` zorunlu, eşik
  yeniden ölçülür.

## Ölçüm (bir makinede, 2026-09-14, 52 çekirdek CPU, GPU yok — kendinde ölç)

- `--full`: 82 dosya / 596 parça, **13,9 s** (mem0 bulut aynı vault'ta: 49 dosya / 281 parça, 236,7 s).
- Arama: **0,20–0,26 s** (mem0: 1,02 s). Hook uçtan uca 0,27 s.
- İsabet (10 Türkçe sorgu + 2 alakasız kontrol): öneksiz + yalnız `##` bölme 7/9; önekli +
  `###` bölme **9/10**; alakasız ikisi de boş. Kaçan: başka sözcüklerle sorulan (paraphrase)
  sorgular — nomic İngilizce ağırlıklı, Türkçe eşanlam zayıf. Anahtar kelimeli sorgu tut.
  Gerekirse denenecek: `bge-m3` (çok dilli, 1,2 GB).
- Skorlar: alakalı ilk sonuç 0,70–0,86, alakasız en çok 0,67 → eşik **0,68**. Aralık dar;
  sınırda (0,68–0,70) tek tük yanlış pozitif normal. nomic'in taban skoru yüksek; mem0'daki
  0,20 eşiği burada anlamsız.
- Sonraki ölçüm (aynı vault, 40 soruluk donmuş set, `recall_olc.py`): 0,68'de ilgisiz soruların 7/10'u kayıt
  enjekte ediyordu, 0,70'te 3/10; doğru enjeksiyon aynı kaldı → paket varsayılanı **0,70** (`beyin.env`).
  Kendi setinle ölç: `.claude/eval/recall.jsonl.example` biçiminde `recall.jsonl` yaz (dev/holdout/ilgisiz),
  `.venv-mem0/bin/python .claude/scripts/recall_olc.py`.
- `###` bölme gerekçesi: `## Closed Threads` altındaki alt başlıklar tek parçaya sıkışınca hedef
  parça 192./600 sıradaydı; ayrılınca 1. sıra.
- Aynı model bellekte başka bir LLM ile yan yana dururken sorgu 2,3–2,6 s'ye sıçradı (model
  takası); servis tek başına çalışırken görülmedi. `OLLAMA_MAX_LOADED_MODELS=2`.
