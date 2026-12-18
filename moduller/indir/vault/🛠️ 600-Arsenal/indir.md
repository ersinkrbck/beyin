---
title: indir — paralel indirme aracı
created: 2026-09-28
modified: 2026-09-28
type: arsenal
status: aktif
tags: [araç, terminal, indirme, ağ]
---

# indir

`~/.local/bin/indir` — bir URL'yi paralel parçalara bölerek indirir. Chrome'un
indirme yöneticisi ya da FDM yerine terminalden.

## Neden

Yavaş sunucuların çoğu **bağlantı başına** hız sınırı uygular, toplam bant
genişliğine değil. Dosyayı N parçaya bölüp N ayrı bağlantıyla çekmek bu durumda
doğrusala yakın hızlanma verir.

Ölçüm (2026-09-28, freedownloadmanager.org, 42 MB):

| Yöntem | Hız | Süre |
|---|---|---|
| Tek bağlantı | 18,8 KB/s | ~37 dk |
| 8 paralel | 214 KB/s | ~3,3 dk |
| 16 paralel | ~280 KB/s | 2,5 dk |

13 kat fark. Sunucu tarafı önbelleğe girdikten sonra aynı dosya 8 parçayla
4 MB/s'ye kadar çıktı.

## Kullanım

```bash
indir <url> [-o dosya] [-n parça] [-c] [-t saniye] [-q]
```

| Seçenek | Anlamı |
|---|---|
| `-o <dosya>` | Çıktı adı. Verilmezse `Content-Disposition`, yoksa URL'den türetilir |
| `-n <sayı>` | Parça sayısı. Varsayılan 16, en fazla 64 |
| `-c` | Devam et — tam inmiş parçaları yeniden indirmez |
| `-t <sn>` | Parça başına zaman aşımı |
| `-q` | İlerleme çubuğunu gösterme |

```bash
indir https://ornek.com/dosya.iso
indir https://ornek.com/dosya.iso -o ~/Downloads/x.iso -n 24
indir https://ornek.com/buyuk.zip -c      # yarıda kalanı sürdür
```

## Davranış

- Yönlendirmeleri (`3xx`) önce çözer, parçaları nihai URL'den çeker.
- Sunucu `Accept-Ranges: bytes` vermiyorsa ya da boyut bilinmiyorsa **tek
  bağlantıya düşer** ve uyarır — hata vermez.
- Parçalar `<dosya>.parts/` altında tutulur; birleşip boyut doğrulandıktan
  sonra silinir.
- Boyut uyuşmazsa parçalar **korunur** ve hata verir — bozuk dosya bırakmaz.
- Ctrl+C parçaları korur; `-c` ile kaldığı yerden devam eder.
- Her parça `--retry 5 --retry-delay 3` ile kendi içinde yeniden dener.

## Bilinen sınırlar

- `aria2c` / `axel` bu makinede **yok**; araç saf `curl` + `bash` ile yazıldı.
- Çok fazla parça bazı sunucularda bağlantı reddine yol açar. 8–24 arası iyi
  çalışıyor; 64 üst sınır ama önerilmiyor.
- Sağlama (checksum) doğrulaması yok, yalnızca boyut kontrolü var. Kritik
  dosyalarda `sha256sum` ile ayrıca doğrula.
- Torrent/magnet desteklemez; sadece HTTP(S).

## Doğrulama (2026-09-28)

- 42 MB dosya 8 ve 16 parçayla indirildi; MD5 tek-parça indirmeyle **aynı**.
- `-c`: iki parça silinip tekrar çalıştırıldı, yalnızca eksikler indi, MD5 aynı.
- Range desteklemeyen yerel sunucuya karşı fallback çalıştı, içerik bit-bit aynı.
- Hata yolları: 404, çözülemeyen alan adı, geçersiz `-n`, bilinmeyen seçenek.

## İlgili

- İlk kullanım bağlamı: Free Download Manager'ın root'suz kurulumu (`~/opt/fdm`).
- Aynı makinede sudo yok — `.deb` paketleri `dpkg-deb -x` ile açılır.

## Ek başlık: `-H`

```bash
indir <url> -H "Cookie: a=b" -H "Referer: https://x.com/"
```

Başlıklar hem `HEAD` sorgusuna hem **her parça isteğine** eklenir. Çerez ya da
`Referer` isteyen sunucular için. Doğrulandı: 8 parçalık indirmede sunucu
başlıkları 9 isteğin hepsinde gördü, içerik bit-bit doğru.

## gofile.io — `indir-gofile`

`~/.local/bin/indir-gofile` — gofile paylaşım linkindeki dosyaları çözüp
`indir` ile paralel çeker.

```bash
indir-gofile https://gofile.io/d/XXXXXX [-o dizin] [-n 16] [-p parola] [--liste]
indir-gofile --wt-nasil     # website token nasıl alınır
```

**Akış:** misafir hesap token'ı al → `/contents` ile klasörü listele →
her dosyanın doğrudan linkini `indir -H "Cookie: accountToken=..."` ile indir.
Klasörleri özyinelemeli gezer, parolalı klasörleri `-p` ile açar (sha256).

### wt (website token) sorunu

Gofile API'si `wt` adlı bir parametre istiyor. Bu token sayfanın
**obfuscated** JavaScript'i (`gofile.io/js/wt.obf.js`, `generateWT()`)
tarafından üretiliyor; statik olarak çıkarılamıyor.

Çözüm: tarayıcıdan bir kez alıp `~/.config/indir/gofile-wt` dosyasına yaz
(ya da `GOFILE_WT` ortam değişkeni). `indir-gofile --wt-nasil` adımları anlatıyor.

### Durum: 2026-09-28 — misafir hesapla ÇALIŞMIYOR

Ölçüm, `/contents` endpoint'ine aynı istek farklı kimliklerle:

| Gönderilen | Yanıt |
|---|---|
| Token yok | `error-token` |
| Geçersiz token | `error-wrongToken` |
| **Geçerli misafir token** | **`error-notPremium`** (HTTP 401) |

Üç farklı hata mesajı, sıralı bir kontrol zinciri gösteriyor: token doğrulaması
**geçiliyor**, sonra yetki aşamasında düşülüyor. Yani engel `wt` değil —
`/contents` misafir (`tier: guest`) hesaplara kapalı. `wt` doğru olsa da geçmez.

Denenip elenenler: `Origin`/`Referer` başlıkları, `Cookie: accountToken=`
(tek başına `error-token`), sayfalama parametreleri (`page`, `pageSize`,
`sortField`). Hiçbiri sonucu değiştirmiyor.

`yz web` (gemini-3.1-pro-high) aynı sonuca varıyor: "`/contents` misafir
hesaplarda `error-notPremium` verir, listeleme yalnızca Premium'a açık."
**Uyarı:** bu yanıtın kaynak bağlantıları jenerik (`https://github.com/`),
yani doğrulanmamış — ama ana iddia yukarıdaki kendi ölçümümle örtüşüyor.

Yetkisiz erişilebilen tek endpoint `GET /servers` (depolama sunucu listesi
döndürüyor), indirme için işe yaramıyor.

### Sonuç

`indir-gofile` yazıldı ve hata yolları çalışıyor, ama gofile ücretsiz hesapları
API'den kestiği sürece **kullanılamaz**. Premium hesapla çalışması beklenir
(denenmedi). Alternatif: sayfayı bir tarayıcıda açıp gerçek dosya linkini
çıkarmak, indirmeyi yine `indir` ile paralel yapmak — link çözme tarayıcıda,
indirme terminalde.
