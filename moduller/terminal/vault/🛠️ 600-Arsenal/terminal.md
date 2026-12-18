---
title: Terminal çalışma alanı — zellij + yan panel + diff pop-up
created: {{TODAY}}
modified: {{TODAY}}
type: tool
status: active
tags: [terminal, zellij, claude-code, hook, tema]
---
# Terminal çalışma alanı

Amaç: Claude ile konuşurken **sağda o an dokunulan dosya**, bir şey yazıldığında **yüzen diff pop-up'ı**.
IDE eklentisinin terminal karşılığı; web/GUI yok. Hepsi root'suz (`~/.local/bin`). İsteğe bağlı katman:
kurmazsan hook'lar yalnız durum dosyası yazar, hiçbir şey bozulmaz.

## Kurulum

```
{{VAULT_PATH}}/.claude/scripts/terminal-kur.sh     # zellij, bat, delta, starship, UbuntuMono Nerd Font → ~/.local/bin, ~/.local/share/fonts
```

Sonra elle (kur.sh yapmaz):
1. `~/.config/zellij/{config.kdl,layouts/claude.kdl}`, `~/.config/starship.toml`, `~/.config/bat/config`
   paketten kopyalanır (kur.sh koyar; varsa `.yeni`).
2. Kabuk rc dosyasına (`~/.zshrc` ya da `$ZDOTDIR/.zshrc`) blok ekle:
   ```
   # >>> beyin terminal >>>  kılavuz: {{VAULT_PATH}}/🛠️ 600-Arsenal/terminal.md ; geri al: terminal-geri-al.sh
   command -v starship >/dev/null 2>&1 && eval "$(starship init zsh)"   # istemiyorsan sil
   alias cc='zellij -l claude'        # sol: kabuk (claude'u burada başlat), sağ: beyin-panel
   # <<< beyin terminal <<<
   ```
3. Terminal emülatöründe fontu `UbuntuMono Nerd Font` yap (simgeler için). Renk teması senin seçimin;
   bat/delta `ansi` temasıyla paleti terminalden alır, ayrı tema dosyası gerekmez.

## Başlatma

```
cc            # = zellij -l claude ; sol: kabuk, sağ: beyin-panel
claude        # sol bölmede başlat (Codex/agy de olur ama onlar paneli tetiklemez)
```

Sağ panel `Read/Edit/Write` ve dosya okuyan/yazan `Bash` (`cat`, `sed -n`, `sed -i`, `>`…) çağrılarında
dosyayı gösterir (ilgili satır vurgulu). Dosya değiştiğinde üstte sağda diff pop-up'ı açılır (`delta`),
**odak claude'da kalır** (`--no-focus`). Pop-up **yeni prompt girene, yeni bir yazma olana ya da oturum
bitene kadar** açık kalır (`panel-kapat.sh`); `beyin.env` `BEYIN_POPUP_SN=20` ile 20 s sonra kendini kapatır.
Auto mode Claude'a Read/Edit/Write yerine Bash kullandırdığı için Bash desteği şart: komuttaki var olan
dosyalar (≤8, ≤2 MB) öncesi/sonrası karşılaştırılır. Elle göstermek (Codex/agy için): `beyin-panel <dosya> [satır]`.

## Tuşlar (zellij varsayılanları)

| Tuş | İş |
|---|---|
| `Alt+f` | yüzen pencereleri göster/gizle |
| `Alt+←/→` | bölmeler arası odak |
| `Ctrl+p` → `x` | odaklı bölmeyi kapat |
| `Ctrl+q` | zellij'den çık (claude'u önce kapat) |
| `Ctrl+o` → `d` | oturumu ayır (detach); `zellij attach` ile dön |

## Parçalar

| Parça | Yer |
|---|---|
| Hook'lar | `.claude/hooks/panel-pre.sh` (kopya), `panel-post.sh` (durum + pop-up), `panel-kapat.sh` (pop-up kapat), `_panel_yol.py` (JSON → dosya/satır) |
| Kayıt | `~/.claude/settings.json` → `PreToolUse` `Edit\|Write\|Bash`, `PostToolUse` `Read\|Edit\|Write\|Bash`, `UserPromptSubmit`+`SessionEnd` → `panel-kapat`, `global-wrap.sh` üzerinden |
| Panel | `.claude/scripts/beyin-panel.sh` → `~/.local/bin/beyin-panel` (symlink, kur.sh kurar) |
| Durum | `$XDG_RUNTIME_DIR/beyin-panel/<zellij oturumu>/{current,before,before.d/,after,popup.id}` |
| zellij | `~/.config/zellij/config.kdl`, `layouts/claude.kdl` (sol %70 kabuk, sağ %30 panel) |
| Prompt | starship, `~/.config/starship.toml` (isteğe bağlı) |
| Kurulum / geri alma | `.claude/scripts/terminal-kur.sh` (idempotent), `terminal-geri-al.sh` |

## Ölçüm (bir makinede, 2026-09-14 — kendinde ölç)

- Kurulum 32 s (5 indirme, ~60 MB). Hook süresi 82 ms (PostToolUse, pop-up dahil); Bash yolu 65 ms.
- İlk canlı test başarısız: auto mode Bash kullandı, hook'lar Read/Edit/Write'a bağlıydı → Bash eklendi, ikinci test geçti.
- Odak testi: pop-up açıkken `zellij action list-clients` → istemci claude bölmesinde kaldı. Geçti.
- zellij dışında `claude`: hook yalnız durum dosyası yazar, çıkış 0, stderr boş.

## Bozulursa

- Pop-up açılmıyor: `echo $ZELLIJ_SESSION_NAME` boş mu? Zellij dışındasın. `which delta zellij`. Bash'te dosya adı komutta geçmiyorsa (değişken, glob) yakalanmaz.
- Panel boş kalıyor: `cat $XDG_RUNTIME_DIR/beyin-panel/$ZELLIJ_SESSION_NAME/current`; hook
  `~/.claude/settings.json`'da mı? `beyin-doktor` çalıştır.
- Font kutu/soru işareti: `fc-list | grep UbuntuMono` boşsa `terminal-kur.sh` tekrar.
- Hepsini geri al: `{{VAULT_PATH}}/.claude/scripts/terminal-geri-al.sh` (binary ve font kalır).
