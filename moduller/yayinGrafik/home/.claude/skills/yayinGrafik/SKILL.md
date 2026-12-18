---
name: yayinGrafik
description: Produces a publication-quality PGFplots figure (standalone .tex + PDF + PNG), either by redrawing an existing low-quality plot (PNG/JPG/PDF screenshot, matplotlib/Excel/gnuplot export, non-compliant .tex) or by creating a brand-new figure from data (CSV/DAT, OpenFOAM postProcessing output, solver logs/residuals, an analytic formula). Self-contained and shareable. Use whenever a line/scatter/log/contour-colorbar figure is to be drawn for a paper, report or thesis, or an existing graph is to be cleaned up / standardized / converted to PGFplots. Triggers on "/yayinGrafik", "bu grafiği düzelt", "grafiği pgfplots yap", "yayın kalitesinde grafik", "grafik çiz", "şu veriyi çiz", "yeni figür", "makale için şekil", "residual grafiği", "plot this data".
user-invocable: true
---

# yayinGrafik — Yayın kalitesinde grafik

Bu skill iki işi aynı standartla yapar:

- **Yeniden çizim:** kalitesiz bir grafiği (öğrencinin PNG/JPG'si, matplotlib/Excel/gnuplot çıktısı,
  kurala aykırı `.tex`) yayın standardında bir PGFplots figürüne çevirir.
- **Sıfırdan figür:** henüz hiç çizilmemiş bir grafiği veriden (CSV/DAT, OpenFOAM `postProcessing/`,
  çözücü logu, analitik formül) doğrudan yayın standardında üretir.

Çıktı her iki durumda da standalone `.tex` + **PDF** + **PNG**. Tamamen bağımsızdır: `sudo`, küme
araçları ya da başka bir skill gerekmez. Tek gereksinim `pdflatex` + `pgfplots` (TeX Live / MacTeX / MiKTeX).

## Öğrenciye tek satır

> `/yayinGrafik grafik.png` (yeniden çizim) ya da `/yayinGrafik veri.csv` (yeni figür) çalıştır. Oluşan
> **PDF**'i (ya da yanındaki **PNG**'yi) gönder. Resim varsa grafiğin **veri dosyasını** da aynı klasöre
> koy: o zaman birebir, kayıpsız çizilir.

## Ne yapar / ne yapmaz

- **Yapar:** veriyi ya da verilen grafiği katı PGFplots kurallarına göre çizer; çok serili, log/semi-log,
  scatter/master-curve, çok panelli figürleri ve kontur colorbar'ını destekler.
- **Yapmaz:** veri **uydurmaz**. Elde yalnızca resim varsa, yalnızca resimde **görünen** eğriyi yaklaşık
  sayısallaştırır ve bunu açıkça "yaklaşık" diye işaretler. Görünmeyen değer, eğilim ya da seri eklemez
  (bkz. Adım 3).

---

## Adım 0: Kuralları yükle

Aynı dizindeki **`PGFPLOTS_RULES.md`** dosyasını oku ve uygula. O dosya bağlayıcı biçim kural setidir
(boyut, renk, tick, legend, grid, eksen, marker, log/lineer politika). Bu dosya iş akışını verir.

## Adım 1: Girdiyi tanı ve kipi seç

| Girdi | Kip | Ne yap |
|-------|-----|--------|
| **Veri dosyası** (`.csv`, `.dat`, `.xy`, `.txt`) | Yeni figür | En iyi durum. Sütunları oku, doğrudan çiz. |
| **Simülasyon çıktısı** (`postProcessing/`, `log.*`, residual, probe, `forceCoeffs`) | Yeni figür | Gereken sütunları ayıkla, `.csv`'ye yaz (Adım 3b), oradan çiz. |
| **Analitik ifade / referans eğri** (kullanıcı formülü verdi) | Yeni figür | `\addplot[..., domain=a:b] {ifade};` ile çiz; formülü kullanıcının verdiği gibi yaz. |
| **Grafik resmi** (`.png`, `.jpg`, `.jpeg`, `.pdf`) | Yeniden çizim | Resmi aç ve oku (eksenler, birimler, aralık, seri sayısı, legend, lineer/log, çizgi/scatter). Sonra aynı klasörde veri dosyası ara. |
| **Uyumsuz `.tex`** | Yeniden çizim | Kurallara göre yeniden yaz; veri yollarını koru. |
| **Klasör / birden çok dosya** | İkisi de | Her figür için ayrı çıktı; çok panelli isteniyorsa birleştir. |

## Adım 2: Figürü tanımla

Aşağıdakileri çıkar (resimden, veri başlıklarından ya da kullanıcının tarifinden) ve çizmeden önce
kullanıcıya **kısaca** özetleyip doğrulat:

- Eksen nicelikleri ve **birimleri** (`$U$ [m/s]`, `$t$ [s]`; kelime değil sembol)
- x/y **aralıkları** ve doğal tick değerleri (veriden: min/max'ın üstündeki en sıkı yuvarlak değer)
- **Seri sayısı** ve her birinin ne olduğu (legend metinleri)
- **Eksen tipi:** lineer / log / semi-log
- **Çizim tipi:** sürekli eğri mi, bağımsız noktalar (scatter/master-curve) mi
- Varsa referans/analitik/literatür eğrisi (1 pt siyah kesikli)

**Sıfırdan figürde** kullanıcı bunlardan bazılarını söylemediyse sor, tahmin etme. Özellikle: hangi
sütun hangi eksene, birim ne, hangi seri referans. Varsayılan seçimin gerekçesi olan durumlarda (ör.
residual → log y, 10^{x} gösterim) seçimi söyle ve devam et.

**Yeniden çizimde** veri dosyasını ara:
- aynı klasör + aynı taban ad (`grafik.png` → `grafik.csv` / `grafik.dat`)
- `data/`, `postProcessing/`, `csv/` gibi komşu klasörler
- bulursan "veriyi buldum, birebir çizeceğim" de.

## Adım 3: Veri politikası (uydurma yok)

### 3a. Öncelik sırası

1. **Veri dosyası ya da simülasyon çıktısı varsa** → ondan çiz (birebir, kayıpsız).
2. **Yalnızca resim varsa** → önce veriyi **iste** ("Birebir ve kayıpsız çıktı için grafiğin
   `.csv`/`.dat` verisini gönderebilir misin?").
3. Veri gerçekten yoksa ve kullanıcı yine de istiyorsa → resimden **yaklaşık sayısallaştır**: yalnızca
   görünen eğri üzerinden makul sayıda nokta oku; **görünmeyen değer, eğilim ya da seri ekleme**.
   Kullanıcıya bunun yaklaşık olduğunu söyle ve `.tex`'in başına
   `% approximate re-digitization from <resim>` yorumunu, figürün kullanılacağı yere de caption notu
   olarak "resimden yaklaşık olarak yeniden çizilmiştir" ekle. Sayısal kesinlik iddia etme.
4. **Sıfırdan figür isteniyor ama ne veri ne formül var** → çizme; hangi veriye ihtiyaç olduğunu söyle.
   Şablonu "örnek" verilerle doldurup teslim etmek veri uydurmaktır.

Bir figür bilimsel bir iddiadır: veriden ya da verilen formülden türetilmeyen bir eğri çizilmez.

### 3b. Simülasyon çıktısından CSV

Ham çıktıyı (boşlukla ayrılmış `.dat`, parantezli OpenFOAM satırları, log satırları) değiştirmeden bırak;
ayıklanan sütunları figürün yanında ayrı bir `.csv`'ye yaz (başlık satırı anlamlı adlarla: `t,Cd,Cl`).
Ayıklamayı yapan komutu/betiği kullanıcıya göster ki tekrar üretilebilsin. Birim dönüşümü (Pa → kPa,
s → ms) yaptıysan sütun adında ya da kullanıcıya söyle.

## Adım 4: Standalone `.tex` oluştur

`template.tex`'i (aynı dizinde) başlangıç noktası al ve `PGFPLOTS_RULES.md`'ye **tam** uy. Kritik
noktalar (tamamı kurallar dosyasında):

- `width=7.5cm, height=6cm` (değişmez)
- Explicit `xtick`/`ytick` **ve** precision için `xticklabels`/`yticklabels`
- Renk sırası: `blue, red, black, cyan!80!black, magenta!70!black, green!20!black, gray`;
  aynı varlık (şema, ağ, terim) bir makalenin her figüründe aynı rengi taşır (kural 3a)
- Çizgi: veri `0.6pt`; referans/analitik/literatür `1pt` **siyah** `dashed`. `thick` vb. YASAK.
- **Sürekli eğride marker YASAK**; marker yalnızca scatter/master-curve'de
  (`only marks, mark=*, mark size=2.5pt`)
- Legend dışarıda/altta/ortada/çerçevesiz, girdiler arası `column sep=0.4cm`
- Lineer eksende bilimsel notasyon YASAK (`scaled x/y ticks=false`); log eksende varsayılan $10^{x}$
- Eksen min/max ilk/son tick ile çakışık; eksen çarpanı (`x10^4`) YASAK
- Eksen etiketi sembol + birim; birim köşeli parantez içinde
- Kontur/alan figüründe colorbar ZORUNLU: `colorbar.tex` şablonu (colorblind-safe; gökkuşağı/jet YASAK)

**Dosya düzeni:** her figür kendi klasöründe: `<figur>/<figur>.tex` ve kullandığı `.csv`/`.dat`
dosyaları **aynı klasörde**; `\addplot table[...] {dosya.csv};` ile oku. `template.tex`'i kopyalarken
`data.csv` örnek dosyasını kopyalama, kendi verini koy.

## Adım 5: Derle (PDF + PNG)

```bash
bash <skill-dizini>/makeGraph.sh <figur>/<figur>.tex          # PDF + PNG (varsayılan 600 dpi)
bash <skill-dizini>/makeGraph.sh <figur>/<figur>.tex 900      # daha yüksek dpi
```

`makeGraph.sh` önce `pdflatex` ile PDF üretir, sonra bulabildiği dönüştürücüyle (`pdftoppm` / `magick` /
`convert` / `gs` / `sips`) PNG'ye çevirir. Derleme hatası olursa log'un son satırlarını gösterir;
`.tex`'i düzeltip tekrar derle. Hiçbir adım `sudo` gerektirmez.

## Adım 6: Gözle kontrol ve teslim

PNG'yi **aç ve bak** (derlenmiş olması doğru olduğu anlamına gelmez). Sonra şu listeyi geç:

- [ ] 7.5×6 cm; eksen min/max tick'lerle çakışık; boş alan yok
- [ ] Explicit tick + ticklabel; lineer eksende bilimsel notasyon yok
- [ ] Renk sırası doğru; sürekli eğride marker yok; referans 1 pt siyah kesikli
- [ ] Legend dışarıda/altta/çerçevesiz, girdiler ayrık okunuyor; etiketler sembol + birim
- [ ] Grid major `0.3pt gray` / minor `0.12pt black!15`
- [ ] (Kontur ise) colorbar var, birim + aralık etiketli, colorblind-safe palet
- [ ] Veriden çıktıysa birebir; resimden çıktıysa "yaklaşık" notu eklendi
- [ ] Yan yana paneller aynı PDF yüksekliğinde (`pdfinfo`)

Kullanıcıya **PDF ve PNG yolunu** ver: "makalede PDF'i kullan; hızlı paylaşım için PNG'yi gönder."

---

## Kapsam

- **Çizgi grafikleri** (tek/çok seri): asıl kullanım.
- **Scatter / master-curve**: her nokta bağımsız bir koşu/ölçüm ise marker serbest.
- **Log / semi-log**: residual, yakınsama, geniş aralıklı eğriler.
- **Çok panelli karşılaştırma**: panelleri aynı ölçekte üret; yan yana paneller aynı PDF yüksekliğinde
  olmalı (kural 1a). Birleştirme için pgfplots `groupplot` ya da (varsa) `montage`.
- **Kontur/alan colorbar'ı**: `colorbar.tex` (taşınabilir, inline colorblind-safe palet).
- **Dönüştürme**: matplotlib/Excel/gnuplot resmini ya da uyumsuz `.tex`'i yayın standardına çevirme.

## Gereksinimler

- **Zorunlu:** `pdflatex` + `pgfplots`. Kontrol: `pdflatex --version`, `kpsewhich pgfplots.sty`.
  `pgfplots` yoksa `tlmgr install pgfplots` (ya da dağıtımın paketi).
- **PNG için (herhangi biri):** `pdftoppm` (önerilir), `magick`/`convert`, `gs`, `sips`. Hiçbiri yoksa
  PDF yine üretilir.
- **Gerekmez:** `sudo`, küme/VPN araçları, başka skill.

## Dosyalar

- `PGFPLOTS_RULES.md`: bağlayıcı biçim kural seti (Adım 0'da oku).
- `template.tex`: standalone çizim şablonu (line/scatter); yanındaki `data.csv` yalnızca şablonun
  kendi başına derlenmesi için örnektir.
- `colorbar.tex`: taşınabilir standalone colorbar şablonu (kontur figürleri).
- `makeGraph.sh`: `.tex` → PDF (+ PNG) derleyici.
- `CHANGELOG.md`: sürüm notları.

## Yasaklar (özet; tamamı PGFPLOTS_RULES.md'de)

- 7.5×6 cm dışında boyut; eksende boş alan ya da çarpan (`x10^4`)
- Sürekli eğride marker; legend'i grafik içine koymak
- Lineer eksende bilimsel notasyon
- Gökkuşağı/jet colormap; colorbar'sız kontur figürü
- Çizgi grafiğinde PNG/JPG kaynak kullanmak (çizim PGFplots ile yeniden üretilir)
- Süs olarak kesikli çizgi (kesik çizgi yalnızca referans ya da aynı rengin varyantı anlamına gelir)
- **Veriden ya da verilen formülden türetilmeyen eğri/değer çizmek**
