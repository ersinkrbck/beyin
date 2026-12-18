---
title: kunye — akademik künye doğrulama ve açık erişim indirme
created: 2026-09-29
modified: 2026-10-02
type: arsenal
status: aktif
tags: [araç, terminal, literatür, doğrulama, akademik]
---

# kunye

`~/.local/bin/kunye` — bir künye listesini alır, her birini **kaynağından doğrular**,
yanlış DOI'leri düzeltir, açık erişim olanları indirir, markdown rapor yazar.

## Neden

Yapay zekâ taraması künye **üretir**, kaynak üretmez. Ölçüm (29 Eyl 2026, bir
literatür taramasında): `yz web`in döndürdüğü **19 künyeden 10'u hatalıydı (%53)**.

| Hata biçimi | Örnek |
|---|---|
| DOI geçerli, **başka makaleye** gidiyor | `10.2514/2.1268` → "Announcements and Acknowledgments" |
| Yazar/yıl yanlış atanmış | `10.2514/1.J061152` "Destarac 2015" → gerçekte **Hart & Schmitz 2022** |
| Yanlış dergi | Pascau 2011 "IJHMT" → doğrusu ***IJNMF*** 65(7) |
| Yanlış arXiv numarası | Bartholomew 2018 için verilen 1709.07372 → **kuantum fiziği** makalesi |

Uydurulmuş künye, uydurulmuş sayıdan tehlikelidir: DOI'si olduğu için **doğrulanmış
görünür** ve kaynakçaya girer; yayına girdikten sonra geri alınması pahalıdır.

## Kullanım

```bash
kunye kaynaklar.bib -o ~/Works/proje/ref --indir
kunye --consensus son --indir              # Consensus önbelleğinden, kota harcamaz
kunye --consensus bc08bfbb                 # belirli bir önbellek kaydı (hash öneki)
kunye 10.2514/1.j054512 10.3390/fluids4020081
kunye listem.txt --rapor rapor.md --sessiz
```

Girdi biçimi **otomatik anlaşılır**: `.bib` (BibTeX), `.ris`, `.csv`, `.json`
(Consensus API çıktısı), düz metin (satır başına DOI ya da başlık), ya da doğrudan
komut satırında DOI/başlık.

| Seçenek | Anlamı |
|---|---|
| `-o, --dizin` | indirme dizini (varsayılan: `.`) |
| `--indir` | açık erişim bulunanları indir (varsayılan: indirmez, yalnız doğrular) |
| `--consensus [son\|hash]` | `~/.cache/consensus/` içinden oku — **ağa çıkmaz, kredi harcamaz** |
| `--rapor DOSYA` | markdown rapor yolu (varsayılan `<dizin>/dogrulama_raporu.md`) |
| `--eposta` | Crossref/Unpaywall nezaket adresi |
| `--sessiz` | yalnız özet |

## Doğrulama zinciri

1. **Crossref DOI içerik-müzakeresi** — `Accept: application/vnd.citationstyles.csl+json`
2. Başlık tutmuyorsa → **Crossref başlık araması**, doğru DOI bulunur ve **düzeltilir**
   (çıktıda `↳ DOI DÜZELTİLDİ` satırı, raporda not)
3. **Unpaywall** ile açık erişim durumu
4. Açıksa **`indir`** ile çekilir; `%PDF` başlığı **ve** `%%EOF` doğrulanır — yarım dosya bırakmaz

"Aynı makale mi?" kararı başlıklardaki 4+ harfli ortak kelime sayısına bakar (≥2 → aynı).

## Dosya adlandırma

`<yazar soyadı><iki haneli yıl>.pdf` → `mazumder24.pdf`, `schmitt79.pdf`, `nambu15.pdf`.
Çakışmada harf eklenir: `li23a`, `li23b`. (kullanıcı kararı, 29 Eyl: açıklayıcı uzun ad yok;
künye ve "ne işe yarar" bilgisi projenin `KAYNAK.md`'sinde yaşar.)

## Bilinen engeller

Bot korumalı siteler indirmeyi 403 ile reddeder — **parçalı indirme bunu aşmaz**, kurum
tarayıcısı gerekir. Araç bunları tanıyıp boşuna denemez, `⛔ bot engelli` yazar:
`sciencedirect`, `mdpi`, `link.springer`, `hindawi`, `wiley`, `arc.aiaa.org`,
`tandfonline`, `sagepub`, `dergipark`, `sto.nato.int`.
Elle denenip aynı engele takılanlar (HTTP 403/524): `consensus.app` (paylaşım linki bile), `re.public.polimi.it`.
Bu engel **yavaş bağlantıdan ayrı bir sorundur**; yavaş bağlantının çaresi `indir -n 16`.

**Elle (`curl` ile) indirilen PDF adlandırılmadan önce doğrulanır:** `head -c4` = `%PDF` ve
`tail -c 1024 | grep -a "%%EOF"`. 29 Eyl'de yarım inmiş 12 MB'lık AGARD raporu "tamam" sanıldı ve açılmadı.

Çalışan açık kaynaklar: **arXiv**, **NASA NTRS**, **Internet Archive** (DTIC kopyaları),
`iccfd.org`, HAL, J-STAGE.

> **Unpaywall yanılabilir:** NASA yazarlı makaleler "paywall" görünse de NTRS'de açık
> olabilir (Balan ve ark. 2020 böyle bulundu). Önemli bir kayıt için NTRS'e ayrıca bak.

## İlgili

- [[consensus]] — akademik arama (kotalı, 30 kredi/ay); `--consensus` ile buraya beslenir
- [[yz]] — çoklu web araştırması; çıktısındaki künyeler **mutlaka** buradan geçmeli
- [[indir]] — paralel indirme; `kunye --indir` bunu kullanır
