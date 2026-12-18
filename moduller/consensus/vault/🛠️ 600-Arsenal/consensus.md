---
title: consensus — akademik arama aracı (API + MCP)
created: 2026-09-29
modified: 2026-09-29
type: arsenal
status: aktif
tags: [araç, terminal, literatür, api, akademik, kota]
---

# consensus

`~/.local/bin/consensus` — [Consensus](https://consensus.app)'un 220M makalelik
akademik arama motorunu terminalden sorgular. Önbellekli, kullanım sayaçlı.

## Neden

Consensus **ücretsiz planı ayda 30 kredi** veriyor ve REST API ile MCP sunucusu
bu havuzu **paylaşıyor**. Dahası sunucu kalan kotayı söylemiyor.

Ölçümler (29 Eyl 2026, iki gerçek çağrı — `api.consensus.app/v1/search`):

| Ne | Ölçüm |
|---|---|
| Kredi muhasebesi | **1 çağrı = 1 kredi**, filtreli olsun olmasın (dashboard 30 → 29 → 28) |
| Kalan kota başlığı | **yok** — yanıtta yalnız `date, server, content-length, content-type, via, alt-svc` |
| Dönen sonuç | 19 ve 20 (`page_size: 20`, `is_end: false`) |
| Yanıt boyutu | 44,8 KB (≈ 12–15 bin token) |
| Süre | 23,5 s (ilk, soğuk?) ve 3,9 s (ikinci) |
| Alan doluluğu | filtresiz n=19: `doi` 16/19, `sjr_best_quartile` 13/19 · `--sjr-max 2` ile n=20: `doi` 20/20 |

Üç sonuç aracın tasarımını belirledi:

1. Kalan kota sorulamıyor → **yerel sayaç** tutulur (`consensus kota`).
2. Ham JSON modele verilemeyecek kadar büyük → ekrana **tablo**, ham JSON diskte.
3. 30/ay bütçede aynı sorguyu iki kez çalıştırmak lüks → **önbellek** zorunlu.

## Kullanım

```bash
consensus ara "MGRIT for compressible flow"          # alt komut yazmasan da olur
consensus "shock buffet onset" --yil-min 2015 --alan eng -o buffet.md
consensus "creatine cognition" --tur "rct,meta-analysis" --insan --sjr-max 1
consensus kota                                        # yerel sayaç
consensus onbellek [--temizle]
```

`consensus ara -h` tam filtre listesini verir: yıl/ay aralığı, `--tur`
(`study_types`), `--sjr-min/--sjr-max`, `--atif-min`, `--ornek-min`, `--alan`
(`domain`), `--dergi`, `--yayinci`, `--ulke`, `--sayfa`, `--insan`,
`--kontrollu`, `--acik-erisim`, `--on-baski-haric`, `--klinik-kilavuz`,
`--tibbi-mod`, `--skor`.

Filtreler ölçüldü (29 Eyl): `--yil-min 2010 --sjr-max 2` → dönen 20 kaydın tümü
2011+ ve quartile ∈ {1, 2}. Yani `sjr_max` **üst sınır çeyrektir** (1 = en iyi),
`sjr_max=2` Q1+Q2 demektir. Dergi çeyreği filtresi konferans bildirilerini de eler
— yan etkisi DOI doluluğunun 16/19'dan 20/20'ye çıkması.

### Çıktı

Varsayılan: hizalı tablo (`# · yıl · atıf · SJR çeyreği · tür · dergi · başlık`),
altında numaralı `takeaway` özetleri (`--ozet-yok` ile kapanır). DOI'si olmayan
kayıtlar ayrıca listelenir — künye doğrulamada başlık aramasına düşmeleri gerekir
(bkz. `kunye` aracı).

- `-o rapor.md` → arşivlenebilir markdown (tablo + özetler + bağlantılar)
- `--json` → önbellekteki ham JSON'un yolunu basar

## Kota disiplini

- **Önbellek isabeti kota harcamaz.** Aynı sorgu + aynı filtreler = aynı hash
  (`~/.cache/consensus/<sha1>.json`), ağa hiç çıkılmaz, çıktıda `[önbellek]` yazar.
  `--tazele` bunu atlar ve **kredi harcar**.
- **Her sayfa ayrı kredi.** `--sayfa 1` ikinci 20 sonucu getirir, 1 kredi daha yer.
- **Sayaç engellemez, sayar.** `~/.local/state/consensus/kullanim.jsonl`; her gerçek
  çağrı bir satır. 25'i geçince ekrana uyarı düşer ama çağrı yine yapılır
  (kullanıcı kararı, 29 Eyl: koruma yok, sadece say).

> **Sayacın kör noktası:** MCP çağrıları OAuth ile doğrudan sunucuya gider, bu
> betikten geçmez. İki kanal birden açıkken yerel sayı **alt sınırdır**. Gerçek
> kalan yalnızca consensus.app dashboard'ında, "current period" grafiğinde.

## MCP ile ilişkisi

Aynı hesap, aynı 30 kredilik havuz. Sunucu: `https://mcp.consensus.app/mcp`
(OAuth 2.0, dinamik istemci kaydı + PKCE S256; kimliksiz istek 401 döner).

Claude Code'a kullanıcı kapsamında eklendi, **ama izin listesine konmadı** —
her arama çağrısında onay sorar. Bilerek: model kendi başına arama yapıp
30 krediyi bir oturumda yakabilir.

```bash
claude mcp add --scope user --transport http consensus https://mcp.consensus.app/mcp
```

Hangisini ne zaman: **CLI** arşivlenecek, filtrelenecek, tekrar okunacak aramalar
için (önbellek + markdown çıktı + sayaç). **MCP** oturum içinde tek seferlik
"bu konuda ne var" sorusu için.

## Tuzaklar

- **`docs.consensus.app` ve `help.consensus.app` Cloudflare ile 403 döner** —
  dört farklı yol, iki tarayıcı kimliğiyle denendi. `api.` ve `mcp.` alt alanları
  temiz (`server: uvicorn`). Doküman okumak için depoya bak:
  [`Consensus-NLP/consensus-api`](https://github.com/Consensus-NLP/consensus-api),
  [`consensus-mcp`](https://github.com/Consensus-NLP/consensus-mcp) — README'ler
  raw.githubusercontent üzerinden iner.
- **`--tam-metin` (`include_full_text_chunks`) ücretli plan özelliği**; ücretsiz
  planda 403 dönmesi beklenir (ölçülmedi).
- **`/v1/quick_search` kullanma** — 2027-02-07'de kaldırılıyor, sözleşmesi
  `/v1/search` ile aynı.
- **Anahtar `~/.zsh/.zshenv`'de** (`600`), `.zshrc`'de değil: `.zshrc` yalnız
  etkileşimli kabuklarda okunur, betikler ve ajanlar göremez.
- **Consensus künye ÜRETİR, kaynak doğrulamaz.** Dönen DOI'ler doğrudan
  kullanılmaz; `kunye` zincirinden (Crossref → Unpaywall) geçirilir.
  Ölçülmüş gerekçe: `kunye.md` → Neden.
