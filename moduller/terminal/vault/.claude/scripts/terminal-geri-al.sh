#!/bin/bash
# Terminal düzenini geri alır: gnome-terminal renk/font, zshrc bloğu, Claude hook'ları, zellij layout.
# Binary'lere (~/.local/bin/zellij,bat,delta,starship) ve fonta DOKUNMAZ; istersen elle sil.
set -u
Y="$HOME/.config/beyin-terminal"

# 1. gnome-terminal (yalnız yedek varsa: ~/.config/beyin-terminal/gsettings.eski + profil.id)
if [ -f "$Y/gsettings.eski" ] && [ -f "$Y/profil.id" ]; then
  SCHEMA="org.gnome.Terminal.Legacy.Profile:/org/gnome/terminal/legacy/profiles:/:$(cat "$Y/profil.id")/"
  while IFS=$'\t' read -r k v; do gsettings set "$SCHEMA" "$k" "$v" && echo "geri: $k = $v"; done < "$Y/gsettings.eski"
else
  echo "atla: gsettings yedeği yok ($Y/gsettings.eski)"
fi

# 2. zshrc bloğu
if grep -q '>>> beyin terminal' "${ZDOTDIR:-$HOME}/.zshrc" 2>/dev/null; then
  sed -i '/^# >>> beyin terminal/,/^# <<< beyin terminal/d' "${ZDOTDIR:-$HOME}/.zshrc" && echo "geri: zshrc bloğu silindi"
fi

# 3. Claude hook'ları (PreToolUse/PostToolUse panel-*)
python3 - <<'PY'
import json,os
p=os.path.expanduser("~/.claude/settings.json"); d=json.load(open(p)); h=d.get("hooks",{}); n=0
for ev in ("PreToolUse","PostToolUse"):
    if ev in h:
        keep=[g for g in h[ev] if not any("panel-" in x.get("command","") for x in g.get("hooks",[]))]
        n+=len(h[ev])-len(keep)
        if keep: h[ev]=keep
        else: del h[ev]
json.dump(d,open(p,"w"),indent=2,ensure_ascii=False); open(p,"a").write("\n"); print(f"geri: {n} hook grubu silindi")
PY

# 4. zellij layout ve config (yalnız bizim yazdıklarımız)
rm -f ~/.config/zellij/layouts/claude.kdl && echo "geri: zellij layout silindi"
grep -q 'Beyin terminal düzeni' ~/.config/zellij/config.kdl 2>/dev/null && rm -f ~/.config/zellij/config.kdl && echo "geri: zellij config silindi"
rm -f ~/.local/bin/beyin-panel
echo "bitti. Kalan: ~/.local/bin/{zellij,bat,delta,starship}, ~/.local/share/fonts/UbuntuMonoNerd, ~/.config/starship.toml, ~/.config/bat/config"
