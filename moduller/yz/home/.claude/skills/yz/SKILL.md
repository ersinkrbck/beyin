---
name: yz
description: Uzun belge/makale okuma, çoklu web araştırması, kod tabanı taraması ve ikinci görüş işlerini `yz` yönlendiricisiyle başka bir modele (Antigravity/Gemini ya da agy içindeki Claude, Codex/GPT) verir; orkestratörken `yz is` ile izole yazan iş de verir; birincil modelin bağlamına yalnızca özet döner. Kullanıcı "makaleyi oku/özetle", "şu URL'yi oku", "web'de araştır", "bu kod tabanında X nerede", "ikinci görüş al", "yz ile" dediğinde ya da sen bu eşiği aşan bir iş görünce çalışır.
---

# yz — işi başka modele ver, özeti al

`yz` `~/.local/bin/yz`'dedir; Bash ile çağır. Çağıran harness env'den gelir (`YZ_CALLER=claude`),
`--from` yazmana gerek yok. Yönlendirme tablosu `~/.config/yz/routes.conf`; insan kılavuzu
`{{VAULT_PATH}}/🛠️ 600-Arsenal/yz.md`.

## Eşik: ne zaman `yz`, ne zaman kendin

| Durum | Yap |
|---|---|
| Tek sayfa, kısa dosya, tek `WebFetch` | Kendin oku |
| Makale, rapor, ≥3 sayfa PDF/HTML, uzun log | `yz oku <dosya\|url> ["odak"]` |
| ≥2 arama gerektiren web araştırması | `yz web "<soru>"` |
| Kod tabanında "X nerede / nasıl akıyor" (bilmediğin repo) | `yz kod <dizin> "<soru>"` |
| Tasarım kararında ikinci görüş | `yz sor "<soru>"` |
| Plan ↔ teslim denetimi, yalnız kullanıcı isteyince (kendiliğinden çağırma, önerme) | `yz denetle <plan.md> <dizin\|dosya>...` |
| Orkestratör olarak uygulama işi dağıtıyorsun (`/orkestra`) | `yz is <repo> "<görev>"`: worktree + bwrap kafesinde yazar, diff'i sen alırsın (`--liste`/`--al`/`--sil`) |
| Alt ajan (Agent/Explore) açmayı düşünüyorsan | `yz` uyuyorsa `yz`; uymuyorsa ya da paralel iş varsa alt ajan serbest (Kurallar.md) |

## Nasıl çağır

```bash
yz oku ~/makaleler/main.pdf "sonuçlar bölümü"
yz web "<araç> son sürüm yeni özellikler"
yz kod ~/projem "hata ölçümü nerede yapılıyor?"
yz sor "<tasarım kararı>: A mı B mi, neden?"
yz denetle ~/.claude/plans/x.md ~/projem dogrulama.log   # git dizini → diff; dosya → diff/içerik
yz is ~/projem "<uzun, tam görev tanımı>" --backend agy --model <agy models listesinden>   # yazan işçi
```

Çıktının ilk satırı `[yz: claude → agy:gemini-4-neon-low, 8 s]` — hangi backend'e gittiğini
ve süreyi kullanıcıya **aynen aktar** (ölçüm kültürü). `yz log --gun` günün istatistiği.

## Prompt'u sen yaz

Kullanıcı bana çerçeve verir, boşlukları ben doldururum. Karşıdaki model bunu yapmaz: kısa prompt'ta yüzeysel ya da
hayal ürünü cevap döner. `yz`'ye giden soru bu yüzden açık ve uzun yazılır: amaç (cevap neye yarayacak), bilinen
bağlam ve kısıtlar, tam olarak ne istendiği, çıktı biçimi (dosya:satır, kaynak URL, sayı), neyin kapsam dışı
olduğu ve "bulamadıysan/okuyamadıysan açıkça söyle". Kullanıcının kısa cümlesini olduğu gibi iletmek yasak.

## Kurallar

- `yz` çıktısı başka bir modelin iddiasıdır: sayıları ve dosya:satır referanslarını kullanmadan
  önce kritik olanları kendin doğrula (`Read`/`Grep`); "doğrulanmadı" işaretlerini koru.
- `yz` hata verirse (exit ≠ 0) kullanıcıya söyle; sessizce kendin yapıp geçme. `exit 2` = çağıran
  bilinmiyor (env eksik) ya da kullanım hatası, `exit 3` = zincirde backend kalmadı, `4` = `is` sırasında ana depo
  değişti (KAÇIŞ?: dur, `git status` ile bak), `124` = zaman aşımı.
- agy içindeki Claude modelleri Google'dan faturalanır ve Claude'dan çağrılabilir (aile kuralını bozmaz).
- Yönlendirme "aile = fatura kesen hesap" kuralıyla çalışır: Claude'dan gelen iş Anthropic
  aboneliğine geri gitmez. `--backend`/`--model` ile zorlamak istisnadır, gerekçesini yaz.
- Girdi gizli veri içeriyorsa (`.env`, anahtar) `yz`'ye verme — dış servise gider.
- `denetle` bulguları hüküm değil iddiadır: tartışma protokolü Kurallar.md'de ("Plan denetimi").
  Doğrulama çıktısını dosyaya yazıp argüman olarak ver, yoksa o adım "kanıtsız" döner.
