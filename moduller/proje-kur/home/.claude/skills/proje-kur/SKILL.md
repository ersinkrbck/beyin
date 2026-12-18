---
name: proje-kur
description: Bir klasörü proje olarak kurar ve kökünde CLAUDE.md üretir. Kullanıcı "bu bir proje", "burası yeni bir proje", "bu klasörü proje olarak kur", "CLAUDE.md oluştur", "projeyi tanı", "burada çalışmaya başlayacağız" gibi bir şey söylediğinde çalıştır. Mevcut dokümanları okuyup diske karşı doğrular, güncel olmayanları ve tuzakları çıkarır, kalıcı proje kuralları dosyasını yazar.
---

# Proje kurulumu — CLAUDE.md üretimi

Amaç: bu projede **bir daha sıfırdan başlamamak**. Üretilen `CLAUDE.md` her oturumda
otomatik yüklenecek, o yüzden kısa ve yüksek sinyalli olmalı.

## Birinci kural: CLAUDE.md README'nin özeti DEĞİLDİR

Aynı bilgiyi iki dosyaya yazarsan zamanla ayrışırlar, çeliştiklerinde hangisinin doğru
olduğu belli olmaz ve **ikisi de güvenilmez olur.**

Doküman iş bölümü:

| Dosya | Sorusu |
|---|---|
| `README.md` | Bu ne, nasıl çalışıyor |
| `run.md` (varsa) | Nasıl işletilir, bozulursa ne yapılır |
| `CHANGELOG.md` (varsa) | Ne değişti |
| `CLAUDE.md` | **Burada nasıl çalışılır, neye dokunulmaz, hangi hata tekrarlanmaz** |

Var olan iyi bir dokümanı kopyalama — **işaret et**.

## Adımlar

### 1. Oku
Kökteki tüm `.md` dosyaları, `package.json` / `requirements.txt` / `pyproject.toml`,
giriş noktası (`cli.py`, `main.*`, `index.*`), `bin/` ve `scripts/` içeriği.

### 2. Diske karşı doğrula — dokümana güvenme
Bu adım atlanamaz; en değerli bulgular buradan çıkar.

- Dokümanda geçen **her dosya ve komut gerçekten var mı?** (`ls`, `grep`)
- Diskte olup dokümanda **olmayan** modüller hangileri?
- Dokümanın "anahtar gerekmez / bağımlılık yok" gibi iddiaları hâlâ doğru mu?
  (`.env`, `.env.example`, `requirements.txt` ile karşılaştır)
- Doküman ile kod arasındaki **tarih farkı** ne? (`ls -la *.md` vs kaynak dosyalar)

Bulduğun her sapmayı `CLAUDE.md`'ye "⚠ README güncel değil" başlığı altında **tablo
halinde** yaz. Dokümanı kendiliğinden düzeltme — kullanıcıya ayrı iş olarak öner.

### 3. Tuzakları çıkar
- Kökte duran tek seferlik yama / test / scratch betikleri → uygulanmışlar mı?
  İdempotent mi? Değilse "ÇALIŞTIRMA" uyarısı yaz.
- Devasa klasörler (`du -sh`) → `.gitignore` kapsıyor mu?
- Terk edilmiş deneyler: diskte büyük yer kaplayan ama kodda **hiç referansı olmayan**
  klasörler (`grep -rl`).
- `.env` / kimlik bilgisi dosyaları → adlarını yaz, **içeriğini asla**.
- Elle alınmış yedek kopyalar (`proje`, `projeBack`, `proje_eski`) → ayrışmışlar mı?
  `diff -rq` ile bak, hangisinin çalışılan ağaç olduğunu netleştir.

### 4. Kapanmış kararları topla
En değerli bölüm budur. "Şu denendi, ölçüldü, reddedildi" listesi olmadan aynı fikir
altı ayda bir yeniden önerilir.

Dokümanlarda geçen reddedilmiş yaklaşımları tabloya çıkar: **konu / karar / neden**.
Gerekçesiz kural yazma — gerekçesiz kural sorgulanır ve boşuna yeniden denenir.

Dokümanlarda yoksa **kullanıcıya sor**: "Bu projede denenip vazgeçilen bir yaklaşım
var mı?" Cevabı bu bölüme yaz.

### 5. Otomasyon fırsatlarını çıkar

Amaç araç önermek değil, **darboğazı bulmak.** Katalogdan seçilen araç işe yaramaz;
darboğazdan doğan araç yarar. Dört soru:

**(a) Neyi elle yapıyor?**
Dokümanlarda insan dikkatine bağlanmış işleri ara:

```bash
grep -inE "elle|gözle|kontrol ed|unutma|hatırla|bakın|emin ol" *.md
```

Üçüncü kez tekrarlanan her el işi araç adayıdır.

**(b) Dokümansız otomasyon var mı?**
`crontab -l`, `systemctl --user list-timers`, `ls .github/workflows/` çıktısını
dokümandaki listeyle **karşılaştır**. Aradaki fark = kimsenin izlemediği iş.
Bozulduğunda haber vermez.

**(c) Sessizce yanlış sonuç üreten yol var mı?**
Yedek zincirlerini ara:

```bash
grep -rnE "fallback|except ImportError|\|\| true|2>/dev/null" --include="*.py" --include="*.sh" .
```

Bunlar hata vermeden çalışır ama daha kötü çıktı üretir — arıza türlerinin en pahalısı.
Sor: bir aşama "başarıyla" bittiğinde hangi arka ucun kullanıldığı görünüyor mu?

**(d) Gözle yapılan kontrolün ölçülebilir kısmı hangisi?**
"Şuna bak" maddelerini ikiye ayır: gerçekten yargı gerektirenler (insanda kalsın) ve
sayıyla ifade edilebilenler (ölçüme çevrilebilir). İkisini karıştırma — her şeyi
otomatikleştirmeye çalışmak, listeyi tümden güvenilmez yapar.

**Çıktı:** bunları `CLAUDE.md`'ye YAZMA — bunlar kural değil, iş önerisi. Kullanıcıya
rapor et, her biri için: **darboğaz ne**, onu kapatacak **en küçük** şey ne.
Sormadan hiçbir şey kurma, hiçbir hook ekleme, hiçbir bağımlılık indirme.

### 6. Yaz

`<proje>/CLAUDE.md` iskeleti:

```markdown
# <proje> — çalışma kuralları

Bu dosya nasıl çalışılacağını anlatır. Sistemin ne olduğu <README.md>'de.

| Ne arıyorsan | Nereye bak |     ← doküman haritası

## Bakış                        ← 1-2 paragraf düzyazı: bu projede iyi iş neye benzer,
                                  neye göre karar verilir (metrik, ölçüt)
## Sınırlar                     ← dokunulmazlar (silinirse/gevşetilirse ne kaybedilir)
                                  + gizli dosya adları (içerik yok); her biri gerekçeli
## KAPANMIŞ KARARLAR            ← adım 4'ün tablosu: konu / karar / neden
## Tuzaklar                     ← adım 2'nin "⚠ güncel değil" tablosu, adım 3'ün bulguları,
                                  tekrarlanmış hatalar; her biri: belirti → sebep → ne yapılır
## Bağlam                       ← yollar, ortam, ilgili Arsenal notu, README/CHANGELOG işaretçisi

Güncelleme: global sözleşmedeki budama kuralı geçerli.   ← her CLAUDE.md bu satırla biter
```

Bu iskelet global sözleşmedeki dört katmanla aynı (`~/.claude/CLAUDE.md`).
**Bakış** ilkedir ve düzyazıyla yazılır. **Sınırlar** keskin ve gerekçelidir. **Tuzaklar** olgudur.
**Bağlam** işaretçidir. Emir kipini sınırlara sakla: bakışı madde listesine çevirirsen model onu
çıkarım yapılacak bir ilke olarak değil, harfiyen uygulanacak bir liste olarak okur.

Boş başlık bırakma. O projede karşılığı yoksa başlığı hiç yazma.

**Tarihçe CLAUDE.md'ye girmez.** "X silindi", "Y eklendi", "kural DEĞİŞTİ", "README güncel (tarih)"
gibi olay kayıtlarının yeri `CHANGELOG.md`. CLAUDE.md yalnızca bugün geçerli olanı tutar. Bir
kararın gerekçesi için tarih gerekiyorsa tek bir parantez yeter: "(kullanıcı, 2026-09-28)".

**Uzunluk:** eşik ve tavan global sözleşmede (`~/.claude/CLAUDE.md` → Süreklilik → Uzunluk eşiği:
150 kritik, 200 tavan). Uzarsa "nasıl çalışır" ayrıntısını README'ye, konuya bağlı tuzakları ilgili alt
dizinin CLAUDE.md'sine taşı ve kökten işaret et.

Eski şablondaki "Bu dosyayı güncelle" kapanışı kaldırıldı. O bölüm yalnızca eklemeyi tarif
ediyordu ve budama adımı olmadığı için dosya tek yönde büyüyordu.

### 7. Raporla
Kullanıcıya **bulguları** anlat, dosyanın içeriğini değil. Özellikle:
güncel olmayanlar, ölü dosyalar, git/yedek durumu ve adım 5'in otomasyon bulguları.
Bunlar genelde onun da bilmediği şeylerdir ve asıl değer oradadır.

## Sonrası

- Projede git yoksa **söyle** (zorlama): geri alma yok demektir.
- Bu proje `~/.claude/CLAUDE.md`'deki genel çalışma sözleşmesine tabidir; onu tekrar
  etme, sadece bu projeye özel olanı yaz.
