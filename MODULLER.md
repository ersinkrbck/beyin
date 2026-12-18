# Modüller

<!-- Bu dosya uret/moduller_md.py ile moduller/*/modul.conf'tan üretilir; elle düzenleme. -->

Çekirdek her zaman kurulur (README §3). Aşağıdakiler `./kur.sh --ile <ad>[,<ad>…]` ile eklenir; sonradan
eklemek için aynı komut yeniden çalıştırılır. "Nerede kullanıyorum" satırları yazarın kendi kullanımıdır.

| Modül | Ne | Platform |
|---|---|---|
| `vektor` | Yerel anlamsal arama | Linux; macOS (test edilmedi) |
| `ruya` | Haftalık rüya turu (hafıza için öneri raporu) | Linux; macOS (test edilmedi) |
| `yz` | Modeller arası yönlendirici (yz) + orkestra | Linux; macOS (test edilmedi) |
| `coklu-harness` | Codex / Antigravity hook'ları | Linux; macOS (test edilmedi) |
| `terminal` | Terminal çalışma alanı | yalnız Linux |
| `bos-cekirdek` | Boş çekirdek ayırıcı | yalnız Linux |
| `yayinGrafik` | Yayın kalitesinde PGFplots figürü (skill) | Linux; macOS (test edilmedi) |
| `kayit` | Oturumda ne kalıcı yazıldı (skill) | Linux; macOS (test edilmedi) |
| `proje-kur` | Klasörü proje olarak kur (skill) | Linux; macOS (test edilmedi) |
| `indir` | Paralel indirme | Linux; macOS (test edilmedi) |
| `kunye` | Künye doğrulama | Linux; macOS (test edilmedi) |
| `consensus` | Consensus akademik arama | Linux; macOS (test edilmedi) |

## `vektor` — Yerel anlamsal arama

- **Ne yapar:** Vault'u Ollama ile yerelde vektörler; `beyin ara "<soru>"` anlamca arar, her prompt'ta ilgili eski kayıtları bağlama ekler. Ağa hiçbir şey çıkmaz.
- **Nerede kullanıyorum:** "Bunu daha önce konuşmuş muyduk?" sorusunda ve bir işe başlarken eski kararı bulmak için. Eşiği kendi soru setimle ölçtüm (recall_olc.py).
- **Ne ister:** Ollama + nomic-embed-text, vault içinde numpy+httpx venv'i (README §4). Yoksa `beyin ara` grep'e düşer, hook sessiz kalır.

## `ruya` — Haftalık rüya turu (hafıza için öneri raporu)

- **Ne yapar:** Son 7 günün oturumlarını ve hafıza dosyalarını birlikte okur; tekrar eden düzeltmeleri, bayat kuralları, unutulmuş konuları ve ölü cron satırlarını tek raporda önerir. Hiçbir şeyi kendisi uygulamaz.
- **Nerede kullanıyorum:** Haftada bir "rüya raporunu işle" deyip önerileri tek tek onaylamak ya da reddetmek için.
- **Ne ister:** claude CLI (haftada birkaç Sonnet çağrısı, aboneliğinden) ve cron. kur.sh crontab'a yazmaz, satırı sana verir.

## `yz` — Modeller arası yönlendirici (yz) + orkestra

- **Ne yapar:** `yz oku|web|kod|sor|denetle|is`: uzun okuma, web araştırması, kod taraması ve ikinci görüşü başka bir abonelikli CLI'ya (Antigravity/Codex/Claude) verir, ana modele yalnız özet döner. `orkestra` skill'i oturumu yönetici olarak yürütür.
- **Nerede kullanıyorum:** Makale/rapor okuturken ve çoklu web araştırmasında ana modelin bağlamını ve kotasını korumak için; geniş ve paralel işlerde orkestra.
- **Ne ister:** claude + en az bir ek CLI (agy ya da codex), hepsi kendi aboneliğinle; API anahtarı yok. `yz is` için bubblewrap (yalnız Linux). macOS: GNU coreutils gerekir (brew install coreutils; gnubin PATH'te), test edilmedi.

## `coklu-harness` — Codex / Antigravity hook'ları

- **Ne yapar:** Codex ve Antigravity'de açılan oturumlar da vault'a günlük özet düşer. Varsayılan olarak bu harness'lere açılış hafızası basılmaz (gizlilik).
- **Nerede kullanıyorum:** Aynı gün birden fazla araç kullandığımda hepsinin izi tek günlükte olsun diye.
- **Ne ister:** codex ve/veya agy CLI.

## `terminal` — Terminal çalışma alanı

- **Ne yapar:** zellij düzeni: solda claude, sağda Claude'un son dokunduğu dosya, her yazmada yüzen diff pop-up'ı. IDE eklentisinin terminal karşılığı; root gerekmez.
- **Nerede kullanıyorum:** SSH üzerinden ya da IDE açmadan çalışırken değişiklikleri anında görmek için.
- **Ne ister:** curl, fc-cache (terminal-kur.sh zellij/bat/delta/starship/Nerd Font'u ~/.local'a kurar).

## `bos-cekirdek` — Boş çekirdek ayırıcı

- **Ne yapar:** `bos-cekirdek N -- <komut>`: makinedeki yükü ve diğer oturumların ayırmalarını görüp boş N çekirdeği verir, süreci oraya bağlar.
- **Nerede kullanıyorum:** Paylaşımlı iş istasyonunda birden fazla oturum aynı anda MPI/CFD koşusu başlattığında çakışmasın diye.
- **Ne ister:** psutil (python3 -m pip install --user psutil), taskset.

## `yayinGrafik` — Yayın kalitesinde PGFplots figürü (skill)

- **Ne yapar:** CSV/log/ekran görüntüsünden sabit bir yayın standardında bağımsız .tex + PDF + PNG figür üretir ya da kötü bir grafiği yeniden çizer.
- **Nerede kullanıyorum:** Makale, rapor ve tez figürleri; residual ve doğrulama grafikleri.
- **Ne ister:** pdflatex + pgfplots; PNG için pdftoppm/magick/gs'den biri.

## `kayit` — Oturumda ne kalıcı yazıldı (skill)

- **Ne yapar:** `/kayit`: bu oturumda hafıza dosyalarına, CLAUDE.md'lere ve CHANGELOG'lara ne yazıldığını listeler; salt okunur.
- **Nerede kullanıyorum:** Uzun bir oturumu kapatmadan önce "neyi kaydettin?" kontrolü.
- **Ne ister:** —

## `proje-kur` — Klasörü proje olarak kur (skill)

- **Ne yapar:** Bir klasörün dokümanlarını okuyup diske karşı doğrular ve kökünde kalıcı proje kuralları dosyası (CLAUDE.md) yazar.
- **Nerede kullanıyorum:** Her yeni çalışma klasörünün ilk oturumunda.
- **Ne ister:** —

## `indir` — Paralel indirme

- **Ne yapar:** Yavaş sunucudan curl aralık istekleriyle paralel parçalı indirme; `indir-gofile` paylaşım bağlantısını çözer.
- **Nerede kullanıyorum:** Bağlantı başına hız sınırı olan sunuculardan büyük veri setleri indirirken.
- **Ne ister:** curl, python3.

## `kunye` — Künye doğrulama

- **Ne yapar:** Yapay zekânın ürettiği künyeyi Crossref/Unpaywall ile doğrular, açık erişim PDF'ini indirir.
- **Nerede kullanıyorum:** Literatür taramasında modelin verdiği kaynakları yazıya koymadan önce.
- **Ne ister:** python3; Crossref nezaket e-postası (KUNYE_EPOSTA).

## `consensus` — Consensus akademik arama

- **Ne yapar:** Consensus API'si ile makale arama: tablo + özet, önbellekli, kota sayar.
- **Nerede kullanıyorum:** Bir konuda hızlı literatür taraması.
- **Ne ister:** Kendi CONSENSUS_API_KEY anahtarın.
