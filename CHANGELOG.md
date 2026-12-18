# CHANGELOG

## 1.1.1 — 2026-12-18

- **`gecmis-import`:** onay metni "yalnız Claude'a gider" diyordu; derleyici `antigravity` seçiliyse içerik Google'a
  gider. Metin artık ayarlı modeli söyletiyor.
- **`ruya`:** bayatlık taraması varsa `🛠️ 600-Arsenal/makine.md`'yi de okur.
- **`kayit`:** oturum kimliği `CLAUDE_CODE_SESSION_ID`'den alınır (scratchpad yolu artık kimliği taşımıyor).
- **`orkestra`:** iş sonunda karşı aileden inceleme turu artık zorunlu değil, tercihe bağlı; daha doğru sonuç verdiği,
  süre ve maliyeti artırdığı söylenerek sorulur.
- **`beyin-doktor`:** commit ve `git init` kendiliğinden yapılmaz, kullanıcıya söylenir.
- **Belge:** `vault/CLAUDE.md` bilgi indeksinin açılışta basılmadığını söylüyor; `yz.md` zincir tablosu
  `routes.conf` ile aynı (agy'den kalkan Argon çıktı).

## 1.1.0 — 2026-12-18

- **Depo:** kurulum paketi kökte, zip yerine `git clone` + `./kur.sh`. Lisans MIT (`LICENSE`).
- **Yeni modül `ruya`:** haftalık hafıza öneri raporu, thread yoklaması, crontab taraması. Rapor sır süzgecinden geçer.
- **Çekirdek:** `yazma-bekci` hook'u (`daily/` ve `knowledge/` elle yazılmaz); açılışta bekleyen rüya raporu satırı;
  "diskte bulunamayan" uyarısında sayı ve slash komutu yanlış alarmı giderildi.
- **`vektor`:** BM25 indeksi ve hibrit arama. `beyin ara`'da açık, hook'ta kapalı.
- **`beyin-doktor`:** kontroller global `settings.json`'a bakar; yeni kontroller rüya turu, yazma bekçisi, BM25, zsh glob;
  Linux'ta dosya yaşı doğru okunur; sır kontrolü ada değil içeriğe bakar.
- **Modül değişikliği:** `cosamGraph` → `yayinGrafik`; `sunum` çıktı. Obsidian logosu paketten çıktı, ikon sistemden gelir.
- **`kur.sh`:** vault yolu kurulum deposuyla aynıysa durur; `link-claude-memory.sh` ipucundaki yanlış yol düzeltildi.
- **Geliştirme:** `uret/dogrula.sh` zip ya da dizin alır; `uret/sizinti.sh --depo` git'e girecek dosyaları tarar.

## 1.0.0 — 2026-12-08

İlk kendi kimliğiyle sürüm.

- **Kimlik:** paket "Beyin 1.0" adını taşıyor. README baştan yazıldı (mimari şekli, kurulum, gece takvimi),
  `beyin.md` fork çerçevesinden çıktı, `PATCHES.md` → `MOTOR-NOTLARI.md`. Kaynak borcu tek yerde: `NOTICE`
  (MIT metni + türetilmiş 14 dosya) ve o dosyaların başındaki kaynak satırı. `.beyin-version` 2.3.0 → 1.0.0.
- **Modüler kurulum:** `scripts/install.sh` → `kur.sh` (`--liste`, `--ile`, `--hepsi`, `--yalniz-cekirdek`,
  etkileşimli seçim). 12 modül `moduller/<ad>/` altında, her biri `modul.conf` + kendi `vault/`/`home/` ağacı.
  Hook'lar çekirdek settings + modül `settings.hooks.json` parçalarından birleşiyor. Şablonlarda
  `<!-- modul:X -->` blokları. Kurulan modüller `.claude/moduller.txt`'e; `beyin-doktor` okuyor.
- **Yeni modüller:** `cosamGraph`, `sunum`, `kayit`, `proje-kur`;
  eski `oneriler/` (`indir`, `kunye`, `consensus`) artık kurulabilir modül. `MODULLER.md` "ne yapar / nerede
  kullanıyorum / ne ister" brifi `modul.conf`'tan üretiliyor.
- **Gece takvimi (`beyin takvim`, `gecmis_takvim.py`):** bekleyen içe aktarım parçalarını sayar, gece/hafta
  tahmini verir, onayla crontab'a tek satır ekler (`PATH` sabitlenir), kuyruk bitince kendini siler.
  `gecmis-import` skill'i ve `import-history.py` önizlemesi bunu önerir.
- **macOS (statik):** `recall.sh` `timeout` yedeği, `indir` `stat -c` → `wc -c`, `.desktop` ve Linux modülleri
  macOS'ta atlanır, `yz` için coreutils notu. Python 3.9 AST denetimi.
- **Politika hizalaması:** `yz denetle` yalnız kullanıcı isteyince (yz skill'i, orkestra, Kurallar, router).
- **Üretim:** `uret/paketle.sh`, `uret/dogrula.sh`, `uret/sizinti.sh`, `uret/moduller_md.py`, `uret/canli-fark.sh`.
