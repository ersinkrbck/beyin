# Beyin (kurulum deposu)

Paylaşılabilir Beyin kurulum paketinin kaynağı. Depo kökü paketin kendisidir (`kur.sh`, `vault/`, `home/`,
`moduller/`); `uret/` onu paketler ve sınar. Bakımcının canlı vault'u ayrı bir dizindir; bu depo ona dokunmaz, yalnız
okur (`uret/canli-fark.sh`).

## Akış

1. Değişikliği `vault/`, `home/` ya da `moduller/<ad>/` altında yap. Canlıdaki bir düzeltmeyi genelleştirerek taşı:
   kişisel değer, proje adı, mutlak yol pakete girmez (`{{VAULT_PATH}}` vb. yer tutucular). Canlı dosyayı paketin üzerine
   kopyalama: paketin kendi genellemeleri var (gizli dizinler, dış enjeksiyon anahtarı, macOS yedekleri).
2. `uret/paketle.sh` → `dist/beyin-<ana.alt>-<tarih>.zip`. `MODULLER.md`'yi `modul.conf`'lardan yeniden üretir; pakette ya
   da git'e girecek dosyalarda sızıntı varsa zip üretmez.
3. `uret/dogrula.sh [zip|dizin]` → geçici HOME'larda kurulum, motor, rüya turu, hibrit arama, gece takvimi, macOS statik
   ve Python 3.9 taraması. `HATA: 0` olmadan commit ve teslim yok; çıktı `dist/dogrulama.log`'a (`| tee`).
   Commit'ten sonra bir de temiz klonda koş: yok sayılan dosya ve kaybolan çalıştırma izni ancak orada görünür.
4. Sürüm `vault/.beyin-version`; değişiklik `CHANGELOG.md`'ye.

## Dokunulmaz / tuzaklar

- **`uret/yasak-terimler.txt` git'e girmez** (`.gitignore`). Gizli proje adları taşır. Yeni bir proje ya da kişi adı
  ortaya çıktıysa listeye ekle. Liste yoksa `sizinti.sh` exit 2 verir, "0 bulgu" demez.
- **NOTICE ve türetilmiş dosyaların başındaki kaynak satırı silinmez.** MIT, telif bildiriminin korunmasını şart koşar.
  Yeni bir türetilmiş dosya eklenirse NOTICE'a da yazılır.
- **Üçüncü taraf ya da kurum logosu girmez.** `sunum` modülü bu yüzden çıktı.
- **Gerçek crontab'a ve `~/.claude`'a test yazmaz.** `gecmis_takvim.py` testleri `BEYIN_CRONTAB` ve
  `BEYIN_TAKVIM_DERLEYICI`, `ruya.py` testleri `--crontab` ve `BEYIN_CLAUDE` ile koşar; bunları testten çıkarma.
- **Sızıntı taraması `LC_ALL=C` ile koşar.** Türkçe yerel ayarda `-i`, ı/i'yi eşitleyip yanlış alarm veriyor. Kişi adları
  listeye kelime sınırıyla yazılır.
- **Modül metni şablonlarda blokla:** `<!-- modul:X -->…<!-- /modul:X -->` ve `<!-- modul-yok:X -->`. kur.sh'nin
  `render()`'ı çözer; işaret satırı kendi satırında, sonunda satır sonuyla durmalı (regex buna bakıyor).
- **kur.sh bash 3.2 ile uyumlu kalır** (macOS). İlişkisel dizi, `${x,,}`, `mapfile` yok; GNU'ya özgü komut
  (`stat -c`, `timeout`, `sed -i` soneksiz) çekirdekte yalnız yedek yoluyla. `dogrula.sh` F bölümü bunu tarar.
- macOS hiç koşulmadı; README bunu açıkça söylüyor. Mac'ten geri bildirim gelirse önce `dogrula.sh` F/G'ye kural
  ekle, sonra düzelt.
