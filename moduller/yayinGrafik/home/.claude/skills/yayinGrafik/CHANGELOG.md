# CHANGELOG — yayinGrafik

## 2026-11-05

- **Kapsam:** skill artık yalnız mevcut grafiği yeniden çizmek için değil, ilk kez oluşturulacak figür
  için de kullanılıyor (veri dosyası, OpenFOAM `postProcessing/`, çözücü logu, analitik formül).
  SKILL.md'ye kip seçimi (Adım 1), sıfırdan figürde sorulacaklar (Adım 2), "veri ya da formül yoksa
  çizme" kuralı ve ham çıktıdan CSV ayıklama (Adım 3b) eklendi; tetikleyiciler genişletildi.
- **Referans eğrisi rengi:** kural 5 (renk sırası) ile 1e (1 pt siyah kesikli = referans) çelişiyordu,
  şablon da referansı mavi çiziyordu. 1e esas alındı: referans/analitik/literatür her zaman siyah,
  kesikli, 1 pt; şablonda veri serisi mavi (sıranın ilki).
- **Legend:** girdiler arasına `column sep=0.4cm`; önceden bir girdinin metni sonrakinin çizgi
  örneğine yapışıyordu (`Analytical——Numerical`).
- **Şablon kendi başına derleniyor:** `template.tex` olmayan `data.csv`'yi okuyup derlenmiyordu
  (`Could not read table file 'data.csv'`); örnek `data.csv` eklendi.
- **Kural numaraları:** konu başlıklarına göre yeniden düzenlendi (eski 1c → 3a, 1d → 3b, 1e → 5a;
  eski 9 ve 17 aynı kuraldı, birleşti; eski 18 → 17).
- **Veri dosyasının yeri:** SKILL.md "aynı klasör", kontrol listesi "figür alt klasörü" diyordu;
  "figürün `.tex`'iyle aynı klasör" olarak birleşti.
- SKILL.md Türkçe karakterlerle yeniden yazıldı (önceden ASCII Türkçe); teslimden önce PNG'ye gözle
  bakma adımı eklendi.
