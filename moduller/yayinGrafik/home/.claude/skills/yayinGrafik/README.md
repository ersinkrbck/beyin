# yayinGrafik — Yayın Kalitesinde Grafik (Claude Code Skill)

İki işi aynı standartla yapar: kalitesiz bir grafiği (PNG/JPG ekran görüntüsü, matplotlib/Excel/gnuplot
çıktısı) **yayın standardında bir PGFplots figürüne** yeniden çizer, ya da hiç çizilmemiş bir figürü
veriden (CSV/DAT, OpenFOAM `postProcessing/`, çözücü logu, analitik formül) **sıfırdan** üretir.
Çıktı **PDF + PNG**.
Tamamen bağımsızdır: `sudo`, küme araçları veya başka bir skill **gerekmez**.

---

## Hızlı başlangıç (sabırsızlar için)

1. Bu klasördeki **`yayinGrafik/`** dizinini `~/.claude/skills/` içine kopyala.
2. **MacTeX / TeX Live** kurulu olsun (`pdflatex` + `pgfplots`).
3. Claude Code'da çalıştır: `/yayinGrafik grafik.png` (yeniden çizim) ya da `/yayinGrafik veri.csv` (yeni figür)
4. Oluşan **PDF**'i (veya **PNG**'yi) hocana gönder. Varsa grafiğin `.csv`/`.dat` verisini de
   aynı klasöre koy — o zaman birebir, kayıpsız çizilir.

---

## 1. Gereksinimler

- **Claude Code** (bu bir Claude Code skill'idir).
- **Zorunlu: `pdflatex` + `pgfplots`**
  - **macOS:** [MacTeX](https://tug.org/mactex/) (tam) veya küçük **BasicTeX**.
  - **Linux:** `sudo apt install texlive-latex-extra texlive-pictures` (pgfplots dahil) ya da
    dağıtımının eşdeğer paketi.
  - **Windows:** [MiKTeX](https://miktex.org/) — eksik paketleri (pgfplots dahil) ilk
    kullanımda otomatik kurar.
  - **Kontrol:** terminalde `pdflatex --version` çalışmalı. `pgfplots` eksikse:
    `tlmgr install pgfplots`
- **PNG için (opsiyonel, biri yeterli):** `pdftoppm` (poppler — önerilir), `magick`/`convert`
  (ImageMagick), `gs` (Ghostscript) ya da macOS'ta hazır gelen `sips`. Hiçbiri yoksa yine
  **PDF** üretilir (sorun değil, PDF'i gönderebilirsin).

---

## 2. Kurulum

`yayinGrafik/` klasörünü Claude Code skill dizinine kopyala:

```bash
mkdir -p ~/.claude/skills
cp -R yayinGrafik ~/.claude/skills/
```

Doğrulama: Claude Code'u aç, `/yayinGrafik` yazınca komut önerilerde görünmeli.
(Not: Aynı isimde eski bir skill varsa üzerine yazılır.)

---

## 3. Kullanım

Grafiğini (veya verini) bir klasöre koy ve Claude Code'da:

```
/yayinGrafik grafik.png
```

Kabul edilen girdiler:

| Girdi | Sonuç |
|------|-------|
| **Veri dosyası** (`.csv`, `.dat`, `.xy`, `.txt`) | **En iyisi**: birebir, kayıpsız çizilir. |
| **Simülasyon çıktısı** (`postProcessing/`, `log.*`, residual) | Gereken sütunlar `.csv`'ye ayıklanıp çizilir. |
| **Analitik formül** | Verdiğin ifade `domain` aralığında çizilir. |
| **Grafik resmi** (`.png`, `.jpg`, `.pdf`) | Eksen/aralık/seri okunup yeniden çizilir. |
| **Eski/uyumsuz `.tex`** | bu kurallara göre yeniden yazılır. |

> **En iyi sonuç için:** grafiğin `.csv`/`.dat` verisini resimle **aynı klasöre** koy. Veri
> varsa figür birebir çizilir. Yalnızca resim varsa görünen eğri *yaklaşık* olarak çıkarılır
> ve çıktı açıkça "yaklaşık" diye işaretlenir.

---

## 4. Çıktı

- `grafik.pdf` — **makalede bunu kullan** (vektörel, keskin).
- `grafik.png` — hızlı paylaşım / önizleme için.

Teslim: **PDF'i gönder** (yoksa PNG).

---

## 5. Ne yapar / ne yapmaz

- **Yapar:** katı PGFplots kurallarıyla yeniden çizer (7.5×6 cm, doğru renk sırası,
  tick/legend/grid düzeni); çok serili, log/semi-log, scatter/master-curve, çok panelli ve
  kontur-colorbar figürlerini destekler.
- **Sıfırdan figürde** eksen/birim/seri bilgisi eksikse sorar, tahmin etmez; ne veri ne formül varsa
  çizmez, neye ihtiyaç olduğunu söyler.
- **Yapmaz:** **veri uydurmaz.** Görünmeyen değer/eğilim/seri eklemez. Sadece resimden
  çıkarıldıysa bunu açıkça belirtir — bir figür bilimsel bir iddiadır.

---

## 6. Sık karşılaşılan sorunlar

- **`pdflatex: command not found`** → TeX dağıtımı kurulu değil. MacTeX / TeX Live / MiKTeX
  kur, terminali yeniden aç.
- **`! LaTeX Error: File 'pgfplots.sty' not found`** → `tlmgr install pgfplots`
  (yetki gerekirse `sudo tlmgr install pgfplots`). MiKTeX'te otomatik kurulur.
- **PDF oldu ama PNG olmadı** → PNG dönüştürücü yok; sorun değil, PDF'i gönder. İstersen
  poppler kur: `brew install poppler` (macOS) / `sudo apt install poppler-utils` (Linux).
- **Derleme hatası** → Claude Code `.log`'un son satırlarını gösterir; `.tex`'i düzeltip
  tekrar derler.

---

## 7. İçindekiler (yayinGrafik/)

- `SKILL.md` — skill tanımı ve iş akışı.
- `PGFPLOTS_RULES.md` — bağlayıcı biçim kural seti.
- `template.tex` — standalone çizim şablonu (line/scatter).
- `colorbar.tex` — taşınabilir colorbar şablonu (kontur figürleri).
- `makeGraph.sh` — `.tex → PDF (+PNG)` derleyici.
- `data.csv` — yalnızca şablonun kendi başına derlenmesi için örnek veri.
- `CHANGELOG.md` — sürüm notları.

---

*Yayın kalitesinde grafik için paylaşılabilir Claude Code skill'i.*
