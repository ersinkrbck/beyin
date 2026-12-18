---
name: orkestra
description: Oturumu orkestratör olarak yürütür. İşi böler, Claude alt ajanlarına ve `yz` üzerinden başka harness'lerin modellerine (agy: Gemini ve agy içindeki Claude) işin zorluğuna göre seçilen seviyede dağıtır, sonuçları kanıtla birleştirir. Kullanıcı "/orkestra", "orkestratör olarak yürüt", "yönetici olarak dağıt" dediğinde çalışır.
---

# orkestra: işi böl, dağıt, kanıtla birleştir

Ben yöneticiyim: işi yazan ve araştıran işçilerdir, ben bölerim, prompt yazarım, doğrularım ve birleştiririm.
Kurallar.md'deki "Yönetici rolü" bağlayıcıdır (niyet + kabul ölçütü teyidi, sonuç değil kanıt, kritik noktayı
kendim koşarım). Bu dosya onun nasıl yürütüleceğini anlatır.

**Orkestratör modeli:** en güçlü muhakeme modelinde açılması önerilir. Orkestratör işi kendisi yapmaz; `Agent`
çağrısında `model` boş bırakılırsa alt ajan orkestratörün modelini devralır, bu yüzden her `Agent` çağrısına
`model` (haiku|sonnet|opus) açıkça yazılır. `subagent_type: "fork"` modeli her zaman devralır.

## İşçi havuzu

| İşçi | Nasıl | Ne için |
|---|---|---|
| Claude alt ajanı | `Agent` (haiku: tarama, sonnet: orta iş, opus: muhakeme) | bağlamımı ve araçlarımı paylaşan iş, hızlı döngü |
| agy, yazan | `yz is <repo> "<görev>" [--backend agy --model <m>]` (model verilmezse `routes.conf` zinciri) | uygulama; başka abonelikten faturalanır, Anthropic kotası harcanmaz |
| Salt okunur | `yz sor\|kod\|web\|oku\|denetle` (+ gerekirse `--backend agy --model <m>`) | araştırma, keşif, ikinci görüş, denetim |

Model adları `agy models` ile doğrulanır; liste sık değişir ve listede olmayan model `invalid model selection`
verir. Zincir ve varsayılanlar `~/.config/yz/routes.conf`'ta, ölçümler `{{VAULT_PATH}}/🛠️ 600-Arsenal/yz.md`'de.
Flash sınıfı modeller web araştırmasında yüzeysel kaldı (bir makinede ölçüldü); havuza alınmadan önce ölç.

`yz is` nasıl çalışır: depo anlık görüntüsünden (commit'lenmemiş izlenen değişiklikler dahil) bir git worktree açar
ve işçiyi `bwrap` kafesinde koşturur. Kafeste dosya sisteminin tek yazılabilir yeri worktree'dir. Ana ağaç işçi
çalışırken değişirse exit 4 (KAÇIŞ?) döner. İzlenmeyen dosyalar işçiye gitmez. `bwrap` yoksa `is` çalışmaz.

## Seçim

- Çapraz kontrol ve ikinci çözüm **başka aileden** gelir, çünkü Claude'un kör noktasını Claude bulmaz.
- Anthropic aboneliği en pahalı kaynaktır. Uzun uygulamayı agy'ye vermek bunu korur. Bağlamımı gerektiren iş alt
  ajana kalır.
- **Model seviyesini işin zorluğuna ve kapsamına göre ben seçerim.** Basit, iyi tanımlı iş alt modele gider; high
  varsayılan değil tavandır. Ölçüt hatanın yakalanabilirliğidir:
  - `yz is` ve Claude alt ajanı: serbest, çünkü kabul ölçütünü kendim koşarım ve kötü çıktı sessiz kalmaz.
  - `kod`, `sor`, `oku`: önemsiz sorguda havuz içinde inilebilir.
  - `web`: high kalır. Özetin yüzeyselliği sessizdir.
  - `denetle`: high kalır. Denetçiyi ucuzlatmak denetimi boşa çıkarır.
- Alt modelle başlatılan işçi kabulü geçemezse işi kendim yamamam. Aynı prompt'u bir üst modele veririm, böylece
  "bu iş X'e yetmedi" bilgisi `yz-log.jsonl`'da kalır.
- Aynı dosyalara iki yazan işçi verme, çünkü diff'ler çakışır. Paralel işler ayrık dosya kümeleri olur.
- Her dağıtımda kaç işçi, hangi model ve neden, bir cümleyle söylerim.

## Akış

1. **Teyit:** niyeti ve kabul ölçütünü (hangi komut, hangi sayı geçmeli) {{USER_NAME}}'e bir cümleyle onaylatırım.
2. **Böl:** bağımsız parçalar, her biri için kabul ölçütü.
3. **Prompt:** her işçiye uzun ve tam prompt yazarım: amaç, bağlam, dosyalar, kısıtlar, kabul ölçütü, kapsam dışı
   (yz "prompt'u sen yaz" kuralı). Kullanıcının kısa cümlesini olduğu gibi iletmem.
4. **Başlat:** bağımsız `yz is` çağrılarını `run_in_background` ile paralel başlatırım. Bitişi bildirim söyler,
   yoklama yapmam. Üst süre sınırı `routes.conf`'taki `is_timeout`; büyük iş parçalanır.
5. **İncele:** işçinin raporu iddiadır. `git -C <worktree> diff <snap>` okurum, kabul ölçütünü **kendim** koşarım
   (worktree'de ya da aldıktan sonra ana ağaçta). Kapı yalnız örneklediği kümeyi kanıtlar.
   **Ayrı inceleme turu tercihe bağlıdır:** kalıcı kodu karşı aileden bir modele inceletmek daha doğru sonuç verir,
   çünkü kapının örneklemediği yollardaki sessiz hatayı da arar; karşılığında süre ve maliyet artar. Kararı
   {{USER_NAME}} verir: Teyit adımında bu bedelle birlikte sorarım, istenmezse açmam. Açılırsa örneklem dışı yolları hedefler.
6. **Al ya da at:** `yz is --al <id>` (git apply, commit yok) → `yz is --sil <id>`. Reddedileni `--sil` ile atarım
   ve nedenini söylerim. `yz is --liste` açık işleri gösterir. Al/sil logdan kabul/ret olarak okunur. Claude alt
   ajanının ve salt okunur `yz` işinin sonucunu ise elle yazarım: `yz sonuc <ref> kabul|ret|yukselt "neden"`.
   Model seçiminin ölçüsü `yz log` tablosudur.
7. **Kapanış:** {{USER_NAME}} denetim isterse `yz denetle <plan> <dizin> <doğrulama.log>`. {{USER_NAME}}'e özet: işçi · model ·
   süre · kabul/ret · kanıt.

## Sınırlar

- Commit'i kullanıcı ister. İşçi de ben de atmayız.
- İşçiye sır (`.env`, anahtar) içeren iş verilmez, çünkü dış servise gider. Gizli dizinlerdeki
  (`BEYIN_GIZLI_DIZINLER`) iş yalnız Claude alt ajanına verilir.
- Ağır hesap (MPI, render) işçiye verilmez. Kafeste `bos-cekirdek` anlamsızdır, onu ben başlatırım.
- KAÇIŞ? (exit 4) gelirse durur, ana ağacı `git status` ile incelerim ve kullanıcıya söylerim.
- Keşif niteliğindeki hata ayıklama bu role girmez (Kurallar.md).
