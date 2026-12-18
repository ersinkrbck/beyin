# Beyin — kendi kendine hatırlayan ikinci beyin

**Sürüm 1.1** · Ersin Karabacak, COSAM · Linux'ta doğrulandı, macOS'ta statik kontrol edildi (koşulmadı)

Claude Code ile her gün çalışan birinin en çok kaybettiği şey bağlam. Dün hangi kararı verdin, geçen hafta hangi
yolu denedin, neden vazgeçtin? Model hatırlamaz; her oturum sıfırdan başlar. Beyin bu açığı kapatır. Hangi
klasörde `claude` açarsan aç, oturum kapanınca konuşmanın özeti bir Obsidian vault'una düşer. Akşamları bu
özetler kavram notlarına derlenir. Ertesi gün açılan oturum, o projenin son durumunu, açık konuları ve
çalışma kurallarını kendiliğinden bilir.

- **API anahtarı yok.** Özet ve derleme senin Claude aboneliğinle, `claude -p` üzerinden çalışır.
- **Veri senin makinende kalır.** Vault yerel bir klasör ve yerel bir git deposu. Anlamsal arama (isteğe bağlı)
  yerel Ollama ile yapılır.
- **Hiçbir şeyin üzerine yazmaz.** Kurulum var olan dosyaya dokunmaz, farklı olanın yanına `.yeni` bırakır.
- **Gizlilik katmanı.** Vault'a yazılan her özette sır süzgeci var (API anahtarı ve parolalar maskelenir).
  Seçtiğin proje dizinlerinin transkripti Claude dışına çıkmaz.

## 1. Nasıl çalışır

```
 herhangi bir projede `claude`                          ertesi gün, herhangi bir projede `claude`
            │                                                          ▲
   oturum kapanır (SessionEnd hook)                       açılış (SessionStart hook): ≤ 9.000 karakter
            ▼                                              Kurallar → bu projenin son kartı → açık konular
   flush.py: transkripti özetler ──► daily/2026-12-08.md               │
                                          │                            │
                       akşam ilk kapanış (18:00 sonrası)               │
                                          ▼                            │
                    compile.py ──► knowledge/concepts/*.md ────────────┤
                                                                       │
   model, oturum biterken yazar ──► 🔮 850-Companion/                  │
        Last-Session (devir kartı) · Threads (açık konular) · Journal ─┘
```

İki katman var. **Makine katmanı** (`daily/`, `knowledge/`) hook'larla kendiliğinden yazılır, elle
düzenlenmez. **İlişkisel katman** (`🔮 850-Companion/`) modelin kendi notlarıdır: son oturumda ne ölçüldü, ne
iddia edildi, hangi konu açık. `CLAUDE.md` ve `Kurallar.md` modele bu protokolü öğretir.

Hook'lar globaldir: `~/.claude/settings.json` her olayda vault'taki `global-wrap.sh`'yi çağırır. Bu yüzden
vault'ta değil, çalıştığın her proje klasöründe açılan oturum kaydedilir ve `**Proje:**` etiketiyle ayrılır.

## 2. Ön koşullar

Zorunlu: Linux ya da macOS, `python3` (3.9+), `git`, `claude` CLI (Claude Code, abonelikli).
Önerilen: Obsidian (vault'u okumak için; motor onsuz da çalışır).
Modüllerin kendi gereksinimleri `MODULLER.md`'de.

## 3. Kurulum

```bash
git clone https://github.com/ersinkrbck/beyin.git beyin-kurulum && cd beyin-kurulum
./kur.sh --liste                  # modüller ve ne işe yaradıkları
./kur.sh                          # etkileşimli: adını, ortağının adını ve modülleri sorar
```

Soru sormadan:

```bash
VAULT=~/Beyin USER_NAME="Adın" COMPANION="Ortağının adı" \
USER_BIO="Ne iş yapıyorsun, beyni ne için kullanacaksın (1-2 cümle)" \
./kur.sh --ile yayinGrafik,kayit,proje-kur
```

`--hepsi` bu platformda çalışan tüm modülleri kurar, `--yalniz-cekirdek` hiçbirini. `DRY_RUN=1` ile önce ne
yazacağını görürsün. Sonradan modül eklemek için aynı komutu yeni `--ile` listesiyle yeniden çalıştır: aynı
olan dosyalar atlanır. `CLAUDE.md`, `Kurallar.md` ve `~/.claude/CLAUDE.md` modüle göre metin taşıdığı için
onların yanına `.yeni` konur; yeni bölümü elle taşı (kendi eklediklerin kaybolmasın diye kur.sh birleştirmez).

**Çekirdek** her zaman kurulur: vault iskeleti, motor (`flush.py`, `compile.py`), hook'lar ve global
sarmalayıcı, sır süzgeci, devir kartı arşivleyici, `beyin-doktor` ve `gecmis-import` skill'leri, gece derleme
takvimi (`beyin takvim`), `beyin` komutu ve `~/.claude/CLAUDE.md` çalışma sözleşmesi şablonu.

**Modüller** (`--ile`, ayrıntı `MODULLER.md`):

| Modül | Ne |
|---|---|
| `vektor` | yerel anlamsal arama ve her prompt'ta ilgili eski kayıtları hatırlatma (Ollama) |
| `ruya` | haftada bir oturumlardan ve hafızadan öneri raporu; sen onaylamadan hiçbir şey değişmez |
| `yz` | uzun okuma ve araştırmayı başka bir abonelikli CLI'ya veren yönlendirici + `orkestra` |
| `coklu-harness` | Codex ve Antigravity oturumları da vault'a yazılsın |
| `terminal` | zellij: solda claude, sağda dokunulan dosya, diff pop-up'ı (Linux) |
| `bos-cekirdek` | paylaşımlı makinede ağır koşulara boş çekirdek ayırır (Linux) |
| `yayinGrafik` | sabit standartta PGFplots yayın figürü (skill) |
| `kayit`, `proje-kur` | "bu oturumda ne kaydedildi" ve "klasörü proje olarak kur" (skill) |
| `indir`, `kunye`, `consensus` | paralel indirme, künye doğrulama, akademik arama |

`kur.sh` altı adımda çalışır ve her adımı numarayla yazar: çekirdek, modüller, hook kablolaması, sözdizimi
kontrolü (`motor: 1` görmelisin), vault için `git init` ve ilk commit, rapor (yazılan / aynı / çakışma).

## 4. Kurulumdan sonra

1. **Obsidian:** "Open folder as vault" ile vault klasörünü bir kez aç.
2. **`~/.claude/settings.json` zaten varsa** kur.sh ona dokunmaz, yanına `~/.claude/settings.beyin.json`
   yazar. Oradaki `"hooks"` (ve varsa `"env"`) bloklarını kendi dosyana ekle. Vault'un kendi
   `.claude/settings.json`'una hook ekleme, yoksa olaylar iki kez tetiklenir.
3. **`<vault>/.claude/beyin.env`:** özet ve derlemenin hangi CLI ve modelle çalışacağı, CPU sınırı, gizli
   dizinler. Her ayarın açıklaması dosyanın içinde.
4. **`~/.claude/CLAUDE.md`:** her projede yüklenen çalışma sözleşmesinin şablonu. Okuyup katılmadığın maddeyi
   sil, "Bağlam" bölümüne kendi makinenin olgularını yaz. Bu dosya zaten varsa yanına `.yeni` konur.
5. **Claude Code hafızası:** `<vault>/.claude/scripts/link-claude-memory.sh <vault>` her projenin
   `~/.claude/projects/*/memory` dizinini vault'ta salt okunur bağlantı olarak gösterir. Yeni proje açtıkça
   yeniden çalıştır.
6. **Modül adımları** kur.sh'nin son çıktısında. `vektor` için kısaca: Ollama'yı kur, `ollama pull
   nomic-embed-text`, vault'ta `python3 -m venv .venv-mem0 && .venv-mem0/bin/pip install numpy httpx`,
   sonra `beyin sync --full` ve `beyin ara "<soru>"`. Ayrıntı vault'taki `🛠️ 600-Arsenal/vektor.md`'de. `ruya` için
   kur.sh'nin bastığı satırı `crontab -e` ile ekle (`🛠️ 600-Arsenal/ruya.md`).

**1.0'dan (zip) geçiş:** bu depoyu klonla, `kur.sh`'yi aynı vault yolu ve modüllerle çalıştır. Değişen motor dosyalarının yanına
`.yeni` konur; kendi değişikliğin yoksa eskisinin yerine geçir. `yazma-bekci` hook'unu `~/.claude/settings.beyin.json`'dan
kendi `settings.json`'una ekle. `cosamGraph` modülünün adı `yayinGrafik` oldu, `sunum` paketten çıktı; kurulu skill'lerin
yerinde kalır.

## 5. Eski sohbetler: içe aktarma ve gece takvimi

Uzun süredir yapay zekâ kullanan birinin asıl birikimi eski sohbetlerindedir. Beyin bunları da sindirir:

1. Vault'ta `claude` aç ve "geçmişimi aktar" de. `gecmis-import` skill'i iki kaynağı tanır: web sohbet
   dışa aktarımları (ChatGPT, Claude, Gemini) ve bu makinedeki CLI geçmişi (Claude Code, Gemini CLI,
   Antigravity, Codex, Copilot). Önce veri akışını anlatır, tarih aralığı ve hariç tutulacak anahtar
   kelimeleri sorar, önizleme gösterir. Onay vermeden hiçbir şey yazılmaz.
2. Sohbetler aylık parçalar hâlinde `daily/import-*.md` dosyalarına yazılır.
3. Akşam derlemesi turda en çok 3 dosya işler. Yüzlerce parçalık bir arşiv bu hızla aylar sürer. Bu yüzden:

```bash
beyin takvim                                        # bekleyen parça, tahmin ve öneri; hiçbir şey yazmaz
beyin takvim kur --gece 6 --saat 03:00              # her gece 03:00'te 6 parça
beyin takvim kur --gece 10 --gunler 1-5             # yalnız hafta içi geceleri 10 parça
beyin takvim kaldir
```

`kur` crontab'ına `# beyin-takvim` etiketli tek satır ekler. Kuyruk bitince satır kendini siler. Her tur
`.claude/scripts/.state/takvim.log`'a bir satır yazar (kaç parça derlendi, kaç kaldı, kaç dakika sürdü).
Her parça Claude aboneliğinden pay yer; gece çalışmasının amacı bu yükü gündüz kullanımından ayırmak. Hızı
abonelik limitine göre sen seçersin. Bir makinede ölçülen değer parça başına yaklaşık 4 dakikadır. Makine o
saatte açık olmalı: kaçan gece telafi edilmez, takvim bir gün kayar.

## 6. Doğrulama

```bash
cd ~/herhangi-bir-proje && claude       # vault'ta değil, bir projede: global hook'un kanıtı
# bir şey konuş, /exit
head -5 ~/Beyin/daily/$(date +%Y-%m-%d).md
```

İlk satırda `**Proje:** ~/herhangi-bir-proje · **Harness:** claude` olmalı. Dosya 2 dakika içinde oluşmadıysa
ya konuşma özetlenecek kadar uzun değildi (normal) ya da bir şey kırık: vault'ta `claude` açıp
`beyin doktor` yaz. Zamanlama şöyle: günlük özet oturum kapanışından birkaç saniye sonra, `knowledge/`
derlemesi 18:00'den sonraki ilk kapanışta düşer, günde bir kez çalışır ve dakikalar sürebilir.

## 7. Bozulursa

| Belirti | Bak |
|---|---|
| Oturumlar `daily/`'ye düşmüyor | `~/.claude/settings.json` hook'ları `global-wrap.sh`'yi çağırıyor mu? `beyin doktor` |
| `daily/` girdisinde `Proje:` satırı yok | `flush.py`'de `[BEYIN-PATCH origin]` (`MOTOR-NOTLARI.md`) |
| Derleme çalışmıyor | `beyin.env`'de `BEYIN_MODEL_RUNNER_COMPILE=claude` mi? `.claude/scripts/.state/compile-state.json` → `last_status` |
| Gece takvimi tur atmıyor | `beyin takvim` (son turlar); `takvim.log` boşsa cron çalışmıyor ya da makine kapalıydı |
| Açılışta Kurallar görünmüyor | açılış 10.000 karakteri aşmış olabilir: `beyin doktor` §3d, `companion_arsiv.py` |
| Hook'lar iki kez tetikleniyor | vault `.claude/settings.json`'a da hook eklenmiş; sil |
| `beyin ara` hep grep'e düşüyor | `vektor` modülü ve Ollama: `curl 127.0.0.1:11434/api/ps`, venv var mı |
| `yz` `exit 2` / `exit 3` | çağıran bilinmiyor (`--from`) / zincirde çalışan CLI kalmadı (`~/.config/yz/routes.conf`) |

**macOS:** çekirdek betikler bash 3.2 ve BSD araçlarıyla uyumlu olacak şekilde tarandı (`stat`, `date`,
`timeout` için yedek yollar var), ama gerçek bir Mac'te koşulmadı. `terminal` ve `bos-cekirdek` macOS'ta
kurulmaz. `yz` GNU coreutils ister (`brew install coreutils`). Takılırsan `beyin doktor` çıktısıyla yaz. `ruya` modülü
sahte bir `claude` ile sınandı; gerçek modelle önerilerin niteliği bu paketin testlerinde ölçülmedi.

## 8. Dosya haritası

```
beyin-kurulum/
├── README.md         bu dosya
├── LICENSE           MIT
├── MODULLER.md       her modül: ne yapar, nerede kullanılıyor, ne ister
├── MOTOR-NOTLARI.md  motorun davranış notları ([BEYIN-PATCH] etiketleri)
├── NOTICE            türetilmiş dosyalar ve kaynak bildirimi
├── beyin.md          ajan için faz faz kurulum spesifikasyonu (elle kurmak ya da bir fazı yeniden yapmak için)
├── kur.sh            tek komut kurulum
├── vault/            çekirdek → vault (klasör iskeleti, motor, hook'lar, skill'ler, şablonlar)
├── home/             çekirdek → $HOME (beyin komutu, sözleşme şablonu, settings örneği)
├── moduller/<ad>/    modul.conf + vault/ ve home/ altında modülün dosyaları
└── uret/             geliştirme: paketleme, sızıntı taraması, doğrulama (kurulumda gerekmez)
```

Kurulumun doldurduğu yer tutucular: `{{VAULT_PATH}} {{VAULT_NAME}} {{HOME}} {{USER_NAME}} {{USER_BIO}}
{{COMPANION}} {{USER_SLUG}} {{PYTHON3}} {{TODAY}} {{CPUSET}}`. Markdown şablonlarındaki
`<!-- modul:X -->` blokları yalnız o modül kuruluysa kalır.

## 9. Kökeni ve lisans

Beyin, 2026 Eylül'ünden beri bir CFD araştırmacısının günlük çalışmasında kullanılan ve ölçümlerle büyütülen
bir sistemdir. İlk kurulum, MIT lisanslı açık kaynak bir ikinci beyin motorunun 2.3.0 sürümüyle yapıldı. O
günden bu yana motorun etrafı ve büyük kısmı yeniden yazıldı: global hook'lar, açılış bütçesi, sır süzgeci,
gizli dizinler, yerel vektör hafıza, gece takvimi ve modüller. Beyin MIT lisanslıdır (`LICENSE`); motordan
türetilmiş dosyalar ve onların özgün lisans metni `NOTICE`'ta. Sayısal değerler (eşikler, süreler) bir makinede ölçüldü; kendi makinende ölç.
