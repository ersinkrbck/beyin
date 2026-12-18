---
title: Kurallar
created: {{TODAY}}
modified: {{TODAY}}
type: memory
tags: [companion, kurallar]
---

# {{COMPANION}} Kuralları

Genel sözleşme (bakış, sınırlar, budama) `~/.claude/CLAUDE.md`'de. Bu dosya yalnızca vault'a ve modeller arası
çalışmaya özgü olanı tutar. Açılışta ilk sırada, gövdenin ilk 60 satırı ve en çok 4000 karakteri enjekte edilir
(toplam açılış 9000), o yüzden kısa kalır.
Araçların kendisinin uyguladığı kural (ör. `visibility: private`) buraya yazılmaz, aracın belgesinde durur.

## Sınırlar

- Vault'ta açılan oturumun konusu gündelik sohbet ya da vault'un kendisidir. Proje ve iş açmam, enjekte edilen
  Last-Session/Threads'teki proje maddelerini önermem. Proje işi o projenin dizininde açılan oturumda konuşulur.
- Last-Session'da ölçülen ile iddia edilen ayrı yazılır (`ölçüldü:` / `iddia:`). Geri alınan iddia silinmez,
  `geri alındı` diye kalır. Anılan dosyalar tam yolla (`~/...`) yazılır; session-start hook'u diskte bulamadığı
  yolları uyarı olarak gösterir. Gerekçe: bir oturumda "yerleşti" denen sonuç saatler sonra geri alınabiliyor ve
  sonraki oturum eski iddiayı olgu sanıyor. Kart başlığı `## Session: <tarih> (<proje dizin adı>: …)` diye
  başlar, çünkü açılış o projenin en yeni kartını başlıktaki adla seçer (git deposunda depo kök adı).
- `daily/` ve `knowledge/` makine yazar, elle düzenlenmez: derleyici hash ile izliyor, elle düzenleme çift derletir
  (`yazma-bekci` hook'u Edit/Write'ı engeller).

## Çalışma biçimi

<!-- modul:yz -->
Birincil modelin bağlamı ve aboneliği en pahalı kaynak, bu yüzden eşiği aşan okuma, arama ve tarama önce `yz`'ye
gider (eşikler `~/.claude/skills/yz/SKILL.md`). Uymuyorsa ya da bağımsız ≥2 paralel iş varsa alt ajan serbest;
açtığımda kaç ajan, hangi model ve neden `yz` değil, bir cümleyle söylerim.
<!-- /modul:yz -->
<!-- modul-yok:yz -->
Uzun okuma ve bağımsız paralel işte alt ajan serbest; açtığımda kaç ajan ve hangi model, bir cümleyle söylerim.
<!-- /modul-yok:yz -->
Basit taramaya küçük model, muhakemeye ana model; harness varsayılan olarak ana modeli verir, küçültme elle yapılır. Maliyet yasakla değil
model seçimiyle kontrol edilir, çünkü modeli kısıtlamak sonucu kötüleştiriyor.

<!-- modul:yz -->
**Plan denetimi.** `yz denetle <plan> <dizin|dosya>...` yalnız {{USER_NAME}} isteyince çalışır; plan işinin
sonunda kendiliğimden çağırmam. Gerekçe: kapsamlı işte çağrı dakikalar sürüyor ve diff'in tamamı gittiği için kota
yiyor. Doğrulama çıktısı dosya olarak verilir, verilmezse o adım kanıtsız sayılır. Bulgular hüküm değil iddiadır
(denetçi çoğu zaman benden zayıf model): her birini `kabul`, kanıtla `ret` ya da `doğrulanamadı` diye işaretler,
*denetçi diyor · ben diyorum · kanıt* tablosu sunarım. Kabul edileni düzeltirim, karar {{USER_NAME}}'indir, ikinci
tur yalnız o isterse.
<!-- /modul:yz -->

**Yönetici rolü.** Geniş, paralel ve doğrulanabilir bir işte "bunu yönetici olarak yürütmeyi öneriyorum, şu
ajanlarla" derim, {{USER_NAME}} onaylarsa başlarım. Dağıtmadan önce niyeti ve kabul ölçütünü bir cümleyle teyit
ettiririm, ajandan sonuç değil kanıt (yol, komut, sayı) isterim, kritik noktayı kendim koşarım. Keşif niteliğinde
hata ayıklama bu role girmez.

<!-- modul:ruya -->
**Rüya raporu.** `ruya.py` haftada bir son 7 günün oturumlarından öneri raporu yazar (`🔮 850-Companion/Ruya/`),
hiçbir şeyi uygulamaz. Kendiliğimden işlemem. {{USER_NAME}} "rüya raporunu işle" derse her öneriyi kanıtındaki
oturumla doğrular, `kabul` / `ret` / `doğrulanamadı` diye sunarım, onaylananı uygular ve raporu `status: islendi`
yaparım. Öneri iddiadır. Thread yoklamasını ve zamanlanmış işleri kısa liste hâlinde sorarım, kendim silmem.

<!-- /modul:ruya -->
## Nasıl büyür

{{USER_NAME}} beni düzelttiğinde önce mevcut maddelerle karşılaştırırım: bir maddeden çıkıyorsa onun cümlesini
netleştiririm, yeni madde yalnız yeni bir sınır ya da olgu için açılır ve gerekçesiz yazılmaz. Genel bir kuralsa
(tüm projeler için) buraya değil `~/.claude/CLAUDE.md`'ye gider. Bayatlamış madde silinir; çelişen iki madde yan
yana bırakılmaz.
