---
title: yz — modeller arası yönlendirici
created: 2026-09-11
modified: {{TODAY}}
type: tool
status: active
tags: [yz, yönlendirme, antigravity, codex, claude]
---
# yz

`~/.local/bin/yz` — bash, ~280 satır. API anahtarı yok; `agy` (Antigravity/Google), `codex`
(OpenAI), `claude` (Anthropic) abonelikli CLI'larını kullanır. Tablo: `~/.config/yz/routes.conf`.

## Neden

Birincil model (Opus 5 / Gemini 3.1 Pro / gpt-5.5) en pahalı kaynak. Makale okuma, web araması,
kod keşfi gibi işler onun bağlamına girmemeli. `yz` işi **başka bir hesabın** ucuz modeline verir,
sadece özet döner. "Aile" = fatura kesen hesap; `yz` çağırana geri yönlendirmez.

## Komutlar

| Komut | Zincir (çağıran atlanır) | Ne döner |
|---|---|---|
| `yz web "<soru>"` | agy neon-high → codex → agy sonnet-5.5-high → claude haiku | ≤200 kelime + kaynak URL |
| `yz oku <dosya\|url> ["odak"]` | agy neon-low → claude haiku → codex | Amaç/Yöntem/Bulgular/Sayılar/Bize dokunan |
| `yz kod <dizin> "<soru>"` | agy hydrogen-high → codex → agy sonnet-5.5-high → claude sonnet | dosya:satır referanslı ≤300 kelime |
| `yz sor "<soru>"` | agy neon-high → codex → agy sonnet-5.5-high → claude sonnet | ≤400 kelime |
| `yz denetle <plan> <dizin\|dosya>...` | agy neon-high → codex → agy opus-5.5-high → claude opus | O1…On söz/teslim/kanıt/hüküm, ≤400 kelime |
| `yz is <repo> "<görev>"` | agy hydrogen-high → agy opus-5.5-high → claude opus | **yazar**: ayrı worktree'de değişiklik + rapor |
| `yz log [--gun]` | — | çağrı, backend dağılımı, karakter, süre, tasarruf |

Zincirdeki model adları bir makinedeki Aralık 2026 hâlidir; `agy models` ile kendi listeni doğrula ve
`~/.config/yz/routes.conf`'u ona göre düzelt.

Seçenekler: `--from claude|agy|codex` (Claude/Codex'te env otomatik; **Antigravity'den elle**),
`--backend`, `--model`, `--timeout N`, `--quiet`.

## İlk ölçümler (2026-09-11, Claude Code'dan; bu paketin çıktığı makine)

| Test | Backend | Süre | Giriş → çıkış | Opus bağlam tasarrufu |
|---|---|---|---|---|
| `oku` main.pdf (93.801 kr metin) | agy gemini-3.8-flash-low | 8,6 s | 94.183 → 3.091 | %96,7 |
| `oku` aynı PDF | codex gpt-5.5 (effort low) | 15,3 s | 94.183 → 1.808 | %98,1 |
| `kod` ~/<proje> "metrik nerede ölçülüyor" | codex | 35,5 s | 330 → 1.625 | (girdi repo) |
| `web` OpenFOAM v2506 | codex (agy izin engeli, düzeltildi) | 22,2 s | 249 → 906 | — |
| `web` AppImage/FUSE | agy gemini-3.8-flash-medium | 40,5 s | 253 → 1.642 | — |
| `sor` bash tuzağı | agy gemini-3.1-pro-low | 20,6 s | 196 → 1.773 | — |

## Bilinen sınırlar

- Headless `agy` araç izni isteyemez, isteyen araç çıktısız düşer. Bu yüzden salt okunur görevler de `bwrap`
  kafesinde koşar: `/` salt okunur, yazılabilir yalnız yz'nin geçici dizini ve `~/.gemini`. `bwrap` yoksa agy
  hop'u atlanır. `oku` girdisi <120 KB ise prompt'a gömülür.
- Codex hafif model adı bilinmiyor; `gpt-5.5` + `model_reasoning_effort=low` kullanılıyor.
- `yz` dış servise gönderir: `.env`, anahtar, gizli belge verme.
- Zincirdeki her backend `timeout` ile çalışır (`routes.conf` `timeout=480`: üst sınıf model web'de 220-370 s
  sürebiliyor); `cpuset=` doluysa `taskset` ile CPU sınırı uygulanır.
- Pro modeller yz'nin katı prompt'unu bazen "görev planı" gibi ele alıyor (n=1): `oku` beş başlıklı özet
  yerine "istediğiniz özetleme için bir plan hazırladım" dedi. Çıktı beklenen biçimde değilse rotayı değil
  prompt'u şüphelen.
- `web` forum/kullanıcı yorumu araştırmasında güvenilmez: flash model yalnız kök alan adı
  (`news.ycombinator.com`, `reddit.com`) verdi, özgül iddiaların bir kısmı doğrulanamadı. Forum işinde doğrudan
  kaynağa git: HN → `hn.algolia.com/api/v1/search?query=…` + `/items/<id>`; Reddit curl'e ve WebFetch'e kapalı
  (403) → `arctic-shift.photon-reddit.com/api/posts/search?subreddit=X&title=Y` (istekler arası ≥8 s).
- `web` YouTube video bağlantısı UYDURABİLİR: bir kanal araştırmasında 5 linkin 4'ü oEmbed'de yoktu. Video
  iddiasını kullanmadan önce `curl -s "https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=<ID>&format=json"`
  ile doğrula.

## Log

`{{VAULT_PATH}}/.claude/scripts/.state/yz-log.jsonl` — satır başı `{ts, caller, cmd, backend, model,
in_chars, out_chars, ms, ok, rc, cwd}`; başarısız hop'ta ek olarak `err` (hata metninin ilk 300 karakteri).
Git'e girmez (`.state/` ignore).
