# Beyin 1.1 — build spec: a second brain that remembers on its own (Linux, macOS untested, multi-harness)

> You are Claude Code (or Codex, or Antigravity). The human in front of you wants their own
> AI-native "second brain" running on Obsidian + an agentic CLI, with memory that survives across
> sessions **and writes itself**. This file is the build spec for Beyin 1.1. Read it once, top to
> bottom, then execute it phase by phase.
>
> The package ships every file already templated. `./kur.sh` does PHASES 2–7 and 9 in one run,
> installs the core plus the modules the user picks (`./kur.sh --liste`, `MODULLER.md`), and refuses
> to overwrite anything. Use this spec to understand, verify, or redo any phase by hand.
>
> | Part | What | Where |
> | --- | --- | --- |
> | Core | vault skeleton, engine (`flush.py` → `daily/`, `compile.py` → `knowledge/`), global hooks via one wrapper, `beyin.env`, secret filter, opening budget, private dirs, companion archive, `beyin-doktor`, `gecmis-import`, night schedule (`beyin takvim`) | PHASE 2–7, 5b, 9 |
> | `vektor` | local semantic search + prompt-time recall (Ollama, nothing leaves the machine) | PHASE 8 |
> | `ruya` | weekly memory review: proposals only, the user approves (cron, Claude) | `MODULLER.md` |
> | `yz`, `coklu-harness` | cross-model router + `orkestra`; Codex/Antigravity hook wiring | PHASE 4b, 4c |
> | `terminal`, `bos-cekirdek` | zellij side panel + diff pop-up; free-core allocator (Linux) | PHASE 8b, 8c |
> | skills and tools | `yayinGrafik`, `kayit`, `proje-kur`, `indir`, `kunye`, `consensus` | `MODULLER.md` |
>
> Engine behaviour that differs from the original engine is tagged `[BEYIN-PATCH <name>]` in the code
> and listed in `MOTOR-NOTLARI.md`; provenance and license in `NOTICE`.

---

## The idea (say this to the user, in their own words)

Most people use an AI chat and it forgets them every session. A second brain fixes that: a local
Obsidian vault for everything they know and do, driven by an agentic CLI, with a memory layer that
survives across sessions. **Memory must be a mechanism, not a discipline.** Session end and
pre-compaction are caught by hooks, a small background call summarizes the conversation into a
daily log, and once a day a compiler turns those logs into linked articles in a knowledge base. The
next morning that knowledge base is already in context. Nobody has to remember anything.

Beyin's mechanism is **global**. Whatever project folder the user opens
their CLI in, the session still lands in the one vault, labelled with where it came from. And if
they run more than one CLI (Claude Code, Codex, Antigravity), all three write to the same memory
and can hand each other work through `yz`.

---

## Rules for you, the agent (read before doing anything)

1. **Speak Turkish to the user by default.** Match the language they write in. This file is
   English so instructions stay precise; the system you build talks to them in Turkish.
2. **Route first, interview second, build third.** Complete STEP -1 before any write.
3. **Never destroy.** If a target file exists, show it and ask. `kur.sh` writes `<file>.yeni`
   next to any differing file and never overwrites; hold yourself to the same rule when working by
   hand. If the user already has a brain, their memory files are read-only for you.
4. **Resolve every `{{PLACEHOLDER}}`** before a file is considered installed. `kur.sh` does it;
   PHASE 10 greps for leftovers. Never leave a literal `{{...}}`.
5. **Don't block on optional steps.** Vector memory, `yz`, Antigravity/Codex wiring, the terminal workspace, the launcher. If one
   fails, log it, tell the user, continue.
6. **Verify each phase** with the check given, then move on. End with the first-run report.
7. **Narrate in short Turkish lines** as you go: "Vault iskeletini kuruyorum...", "Global hook'u
   bağlıyorum...", "Yerel vektör hafızayı kuruyorum...".
8. **Zero cost, zero API keys for the core.** Summarizer and compiler run on the subscription the
   user already pays for (`claude -p`, or `agy -p` if they chose Antigravity). Semantic search
   runs on a local Ollama model; there is no key anywhere in this package.
9. **Hooks are global, once.** They live in `~/.claude/settings.json` and call
   `global-wrap.sh`. Never add the same hooks to the vault's `.claude/settings.json`: inside the
   vault they would fire twice.
10. **Measure before you claim.** Timings and thresholds in this file were measured on one machine
    on 2026-09-11/14 and are labelled so. Re-measure on the user's machine before quoting them.

Placeholders `kur.sh` resolves (the same names appear inside the shipped files):

| Placeholder | Source | Example |
| --- | --- | --- |
| `{{VAULT_PATH}}` | `VAULT` env, default `~/Beyin` | `/home/ayse/Beyin` |
| `{{VAULT_NAME}}` | basename of the vault | `Beyin` |
| `{{HOME}}` | `$HOME` | `/home/ayse` |
| `{{USER_NAME}}` | question 1 | `Ayşe` |
| `{{USER_BIO}}` | question 2 | `Ürün tasarımcısı, yan projeler yürütüyor` |
| `{{COMPANION}}` | question 3 | `Echo` |
| `{{USER_SLUG}}` | ascii slug of the name (reserved; unused since the vector layer went local) | `ayse` |
| `{{PYTHON3}}` | `command -v python3` | `/usr/bin/python3` |
| `{{TODAY}}` | `date +%F` | `2026-09-14` |
| `{{CPUSET}}` | `CPUSET` env, default empty = no limit | `0-51` |

Markdown templates also carry module blocks: `<!-- modul:X -->…<!-- /modul:X -->` is kept (markers removed)
only if module X is installed, `<!-- modul-yok:X -->…` only if it is not. `kur.sh` records the installed
modules in `{{VAULT_PATH}}/.claude/moduller.txt`.

---

## STEP -1: Platform gate

- **Linux (Debian/Ubuntu family):** this is the verified lane. Continue.
- **macOS (statically checked, never run on a Mac):** the engine is identical; install Obsidian and the
  CLIs with Homebrew. `kur.sh` skips the `.desktop` launcher and the Linux-only modules (`terminal`,
  `bos-cekirdek`). `taskset` and `systemd --user` do not exist: leave `BEYIN_CPUSET` empty and run
  `ollama serve` via launchd or by hand. `yz` needs GNU coreutils (`brew install coreutils`, gnubin first
  in `PATH`). Tell the user plainly that this lane is untested and ask them to report `beyin doktor`.
- **WSL:** stay entirely inside the Linux lane; the vault must live on the Linux filesystem.
- **Native Windows:** not covered by this package (hooks are POSIX shell); use WSL.

## STEP 0: Is there already a brain?

Ask in Turkish: **"Daha önce kurulmuş bir beynin var mı? Varsa klasör yolunu ver."** Then scan
`~/Documents` and the default `~/Beyin` for a folder holding both `CLAUDE.md` and
`🔮 850-Companion/`:

```bash
for d in "$HOME/Beyin" "$HOME/Documents"/*/; do
  [ -f "$d/CLAUDE.md" ] && [ -d "$d/🔮 850-Companion" ] && echo "beyin: $d ($(cat "$d/.beyin-version" 2>/dev/null || echo 'sürüm yok'))"
done
```

A hit means: run `kur.sh` against that vault with the modules the user wants; it skips identical files
and writes `.yeni` next to differing ones (read the report, merge with the user). Never build a fresh vault
next to an existing one without saying so and getting a yes.

---

## PHASE 0: Interview

Machine name → vault name is **not** derived here; the vault is called whatever the folder is
called (default `Beyin`). Ask exactly these, conversationally, in Turkish:

1. **İsmin ne?** → `USER_NAME`
2. **Ne iş yapıyorsun, bu beyni en çok ne için kullanacaksın?** (1–2 cümle) → `USER_BIO`
3. **AI ortağına ne isim vermek istersin?** → `COMPANION`
4. **Vault nereye kurulsun?** default `~/Beyin`; confirm before creating anything → `VAULT`
5. **Makinede CPU sınırı var mı?** (shared box, `taskset` needed?) default none → `CPUSET`
6. **Hangi modüller?** Show `./kur.sh --liste` (or `MODULLER.md`) and let them pick. Hints: `yz` and
   `coklu-harness` only make sense with **at least two** of `claude`/`codex`/`agy`; `vektor` downloads a
   ~300 MB local model (no key, nothing leaves the machine); `terminal`/`bos-cekirdek` are Linux-only.
7. **Eski sohbet geçmişin var mı?** (ChatGPT/Claude/Gemini exports, or CLI history on this machine.) If
   yes, plan PHASE 5b's import and night schedule after the install.

Scope is always `full` here (all folders are created; unused ones stay empty and cost nothing).

---

## PHASE 1: Prerequisites (Linux, verified)

```bash
BEYIN_MISSING=0
command -v python3 >/dev/null 2>&1 && echo "python3 ✓ $(python3 -V 2>&1)" \
  || { echo "🔴 python3 YOK: apt install python3"; BEYIN_MISSING=$((BEYIN_MISSING + 1)); }
command -v claude >/dev/null 2>&1 && echo "claude CLI ✓" \
  || { echo "🔴 claude CLI YOK (alias-only kurulum olabilir)"; BEYIN_MISSING=$((BEYIN_MISSING + 1)); }
command -v git >/dev/null 2>&1 && echo "git ✓" || { echo "🔴 git YOK"; BEYIN_MISSING=$((BEYIN_MISSING + 1)); }
for opt in codex agy obsidian taskset; do command -v $opt >/dev/null 2>&1 && echo "$opt ✓ (opsiyonel)" || echo "$opt yok (opsiyonel)"; done
python3 -c 'import venv' 2>/dev/null && echo "venv ✓" || echo "python3-venv yok: vektör hafıza için PHASE 8'deki --without-pip yolu"
for opt in ollama zellij delta bat; do command -v $opt >/dev/null 2>&1 && echo "$opt ✓ (opsiyonel)" || echo "$opt yok (opsiyonel: PHASE 8 / 8b)"; done
echo "ONKOSUL SONUC: $BEYIN_MISSING eksik"
```

`ONKOSUL SONUC: 0` lets you go on. Obsidian on Linux: AppImage from https://obsidian.md/download
(needs FUSE: `apt install libfuse2` on 22.04) or the Snap/Flatpak. Not required for the engine —
the vault is plain Markdown — but required for the launcher and for the human to read their brain.

Known Linux gotchas (measured, 2026-09-11): no `python3-venv` package without root → PHASE 8 uses
`python3 -m venv --without-pip` + `get-pip.py`; no `uv`, not needed; `rg` may be a shell function
inside Claude Code rather than a binary → `beyin ara --rg` falls back to `grep`.

---

## PHASE 2: Create the vault skeleton

`kur.sh` step 1 creates this from `vault/` in the package; step 2 adds each chosen module's
`moduller/<name>/vault/` on top. Full layout with every module:

```
{{VAULT_PATH}}/
├── .claude/
│   ├── hooks/           core: global-wrap.sh lib.sh session-start.sh prompt-counter.sh session-end.sh pre-compact.sh yazma-bekci.sh
│   │                    vektor: recall.sh · terminal: panel-pre.sh panel-post.sh panel-kapat.sh _panel_yol.py
│   ├── scripts/         core: flush.py compile.py graf_kontrol.py _portalock.py _sir_suzgec.py companion_arsiv.py
│   │                          import-history.py gecmis_takvim.py link-claude-memory.sh
│   │                    vektor: _vektor.py vektor_sync.py beyin_ara.py recall_olc.py ollama-isit.sh
│   │                    coklu-harness: antigravity_hooks.py render_*_hooks.py · bos-cekirdek: bos_cekirdek.py
│   │                    terminal: beyin-panel.sh terminal-kur.sh terminal-geri-al.sh
│   ├── skills/          beyin-doktor/ gecmis-import/
│   ├── beyin.env        runner, models, cpuset, vector knobs, private dirs, pop-up timer — in git, no secrets
│   ├── moduller.txt     installed modules (beyin-doktor reads it)
│   └── settings.json    deliberately empty: {"_beyin_note": "..."}
├── .agents/hooks.json + skills→../.claude/skills      (coklu-harness: Antigravity, rendered)
├── .codex/hooks.json  + hooks→../.claude/hooks         (coklu-harness: Codex, rendered)
├── AGENTS.md → CLAUDE.md
├── 🛠️ 600-Arsenal/<module>.md                          (human manuals of installed modules)
└── 📥 000-Inbox … 📦 900-Archive, daily/, knowledge/, 🔮 850-Companion/, 📋 Templates/
```

`.gitignore` (shipped) ignores `settings.local.json`, `.env`, `.venv-mem0/` (the vector layer's venv; the name is historical), both `.state/` dirs,
`.claude/backups/`, `__pycache__`, Obsidian workspace files. `.beyin-version` = `1.1.0`.

Check: `ls -la "{{VAULT_PATH}}"` shows the emoji folders, `AGENTS.md -> CLAUDE.md`, `.beyin-version`.

---

## PHASE 3: Write the router (`CLAUDE.md`)

Shipped as `vault/CLAUDE.md`, templated: a task table (with `beyin takvim`, and `beyin ara` if `vektor` is
installed) and the Claude-memory symlink folder; a **`yz` section** (module block, present only with `yz`);
a **machine-notes section** the user fills (CPU limit, git/remote policy).
`AGENTS.md` is a symlink to it so Codex and Antigravity read the same router.

`~/.claude/CLAUDE.md` (the global working contract: no flattery, measure before claiming, plan mode
for non-trivial work, mandatory end-of-session memory writes, documentation roles) is shipped in
`home/.claude/CLAUDE.md`. It is a template of one user's contract; tell the user to fill the
"Bağlam" section (machine facts) and delete anything they disagree with. It is loaded in every project, not only the vault.

---

## PHASE 4: The engine — hooks, scripts, global wiring

The engine is derived from an MIT-licensed engine (see `NOTICE`) and changed in tagged places; the full
list is `MOTOR-NOTLARI.md` (each findable by its `[BEYIN-PATCH <name>]` tag). The main ones:

| Patch | File | Why |
| --- | --- | --- |
| `origin` | `flush.py`, `antigravity_hooks.py` | daily entries get a `**Proje:** ~/x · **Harness:** claude\|agy\|codex` line; with global hooks every project writes to one vault, the source label is mandatory |
| `agy-model` | `flush.py`, `compile.py` | `BEYIN_AGY_MODEL[_COMPILE]` passes `--model` to `agy -p` (summary and compilation models chosen separately) |
| `runner-compile` | `compile.py` | `BEYIN_MODEL_RUNNER_COMPILE` lets the compiler run on a different CLI than the summarizer (headless `agy` cannot write files — permission auto-deny, measured `fail:no-changes`) |
| `vektor-sync` | `flush.py`, `compile.py` | after a daily/knowledge write, spawn `vektor_sync.py` detached; no venv → never spawns |

### 4.1 Global wrapper

`global-wrap.sh` is the only thing `~/.claude/settings.json` calls. `kur.sh` builds the hooks from the core
`home/.claude/settings.json.example` (session-start, prompt-counter, session-end, pre-compact) plus each chosen
module's `settings.hooks.json` (`vektor` → recall, `terminal` → panel-*, `yz` → `env.YZ_CALLER`). With every
module the result is:

```json
"hooks": {
  "SessionStart":     [{"hooks":[{"type":"command","command":"\"{{VAULT_PATH}}/.claude/hooks/global-wrap.sh\" session-start","timeout":15}]}],
  "UserPromptSubmit": [{"hooks":[{"type":"command","command":"\"{{VAULT_PATH}}/.claude/hooks/global-wrap.sh\" prompt-counter","timeout":5},
                                 {"type":"command","command":"\"{{VAULT_PATH}}/.claude/hooks/global-wrap.sh\" recall","timeout":6},
                                 {"type":"command","command":"\"{{VAULT_PATH}}/.claude/hooks/global-wrap.sh\" panel-kapat","timeout":3}]}],
  "SessionEnd":       [{"hooks":[{"type":"command","command":"\"{{VAULT_PATH}}/.claude/hooks/global-wrap.sh\" session-end","timeout":10},
                                 {"type":"command","command":"\"{{VAULT_PATH}}/.claude/hooks/global-wrap.sh\" panel-kapat","timeout":3}]}],
  "PreCompact":       [{"hooks":[{"type":"command","command":"\"{{VAULT_PATH}}/.claude/hooks/global-wrap.sh\" pre-compact","timeout":10}]}],
  "PreToolUse":       [{"matcher":"Edit|Write|NotebookEdit","hooks":[{"type":"command","command":"\"{{VAULT_PATH}}/.claude/hooks/global-wrap.sh\" yazma-bekci","timeout":5}]},
                       {"matcher":"Edit|Write|Bash",      "hooks":[{"type":"command","command":"\"{{VAULT_PATH}}/.claude/hooks/global-wrap.sh\" panel-pre","timeout":5}]}],
  "PostToolUse":      [{"matcher":"Read|Edit|Write|Bash", "hooks":[{"type":"command","command":"\"{{VAULT_PATH}}/.claude/hooks/global-wrap.sh\" panel-post","timeout":5}]}]
},
"env": {"YZ_CALLER": "claude"}
```

What the wrapper does, in order: exits silently if `BEYIN_INVOKED_BY` is set (so `yz` and the
engine's own subprocesses never re-trigger hooks); saves the real project dir as
`BEYIN_SOURCE_PROJECT` and pins `CLAUDE_PROJECT_DIR` to the vault (`lib.sh` derives
the vault from that variable); exits 0 if the named hook file is absent (module not installed); sets `BEYIN_HARNESS=claude`; sources `beyin.env`; runs the real
hook under `taskset` only if `BEYIN_CPUSET` is non-empty.

`kur.sh` step 3 writes `~/.claude/settings.json` if absent; if present it writes
`~/.claude/settings.beyin.json` next to it and tells the user to merge. Do the merge for them if asked, but show the diff first
(rule 3). Do **not** touch the `permissions.deny` list they may already have.

### 4.2 `beyin.env`

One file, sourced by the wrapper and by the `beyin` CLI. Keys and defaults are documented inline;
the decisions the user must make: `BEYIN_MODEL_RUNNER` (`claude` unless `agy` is installed and they
want Google's quota to absorb summaries), `BEYIN_MODEL_RUNNER_COMPILE` (keep `claude`; see patch
`runner-compile`), `BEYIN_CPUSET` (empty unless the machine is shared). Never put a key here.

Check:

```bash
V="{{VAULT_PATH}}"
for H in "$V"/.claude/hooks/*.sh; do bash -n "$H" || echo "HATA $H"; done
python3 -m py_compile "$V"/.claude/scripts/*.py && echo "motor ✓"
grep -c 'BEYIN-PATCH' "$V"/.claude/scripts/flush.py "$V"/.claude/scripts/compile.py   # ≥3 and ≥3
echo '{"session_id":"t","cwd":"'"$HOME"'","hook_event_name":"SessionStart"}' \
  | CLAUDE_PROJECT_DIR="$HOME" "$V/.claude/hooks/global-wrap.sh" session-start | head -c 300   # JSON with additionalContext
```

### PHASE 4b: Antigravity and Codex wiring (module `coklu-harness`)

Both CLIs read the same engine through thin adapters:

- **Antigravity:** `render_antigravity_hooks.py --vault "$V"` writes `$V/.agents/hooks.json`
  (PreInvocation/Stop → `antigravity_hooks.py`, which translates to the engine and, via patch
  `origin`, recovers the workspace path). Copy it to `~/.gemini/config/hooks.json` for global
  effect. Headless `agy` cannot grant tool permissions: add `read_url(*)` to
  `~/.gemini/antigravity-cli/settings.json` `permissions.allow` so `yz web` works; leave
  compilation on `claude`.
- **Codex:** `render_codex_hooks.py --vault "$V"` writes `$V/.codex/hooks.json` (SessionStart /
  UserPromptSubmit / PreCompact / SessionEnd → the same `.sh` hooks via the `.codex/hooks`
  symlink). Copy to `~/.codex/hooks.json`. Verified 2026-09-11: sessions from three different
  project folders under claude/agy/codex all landed in `daily/` with the right `Proje`/`Harness`.

`kur.sh` step 3 does both renders and both global copies when `coklu-harness` is chosen (never overwriting).

### PHASE 4c: `yz`, the cross-model router (module `yz`)

`~/.local/bin/yz` (bash, ~290 lines, zero API keys). Sends long reads, multi-search web research,
codebase exploration and second opinions to a **different** subscription CLI than the caller and
returns only a summary, so the primary model's context stays small. Routing table
`~/.config/yz/routes.conf` (`task|backend[:model]|…`); the caller's own harness is removed from the
chain; unknown caller → refuse (`exit 2`), never silently misroute. Every call is logged to
`$V/.claude/scripts/.state/yz-log.jsonl` (`yz log --gun`). Skill `~/.claude/skills/yz/SKILL.md`
teaches the agent the threshold ("≥3 pages → `yz oku`"); manual `🛠️ 600-Arsenal/yz.md`.

Tasks: `web`, `oku`, `kod`, `sor`, and `denetle <plan.md> <dir|file>...` — only when the user asks, the plan plus git diffs/new files (and any verification output given as a file) go to another model,
which returns kept/broken/unproven per promise. Findings are claims, not verdicts (`Kurallar.md` → Plan denetimi).
Agy model names change often: verify with `agy models` and edit `routes.conf`.

Requires ≥2 of `claude`/`codex`/`agy`. With one CLI, don't install the module; the router and `Kurallar.md`
then carry no `yz` text (module blocks). Measured (2026-09-11, one machine): a 94k-char PDF via
`yz oku` came back as 3,1k chars in 8,6 s on `agy` flash — 96,7 % less primary context.

Check: `YZ_CALLER=claude yz sor "2+2?"` prints a `[yz: claude → <backend>, N s]` first line.

---

## PHASE 5: Seed the companion memory

Shipped templated in `vault/🔮 850-Companion/`: `Core.md` (identity, model-independent),
`Kurallar.md` (starter rules with their *why*: vault sessions stay on the vault, measured vs claimed in the
hand-off card, never hand-edit `daily/`/`knowledge/`, subagents with model choice, and the `yz` rules if
installed), and empty `Last-Session.md`, `Threads.md`, `Journal.md`. **The folder name `🔮 850-Companion` is fixed**;
`{{COMPANION}}` lives inside the files.

### PHASE 5b: Claude Code memory symlinks, history import, night schedule

Claude Code keeps its own per-project memory in `~/.claude/projects/<key>/memory/`. Do not copy it:
`"$V/.claude/scripts/link-claude-memory.sh" "$V"` symlinks each one into `🔮 850-Companion/claude-memory/<project>/`
so Obsidian indexes it and the router can point at it (read-only by convention). Re-run whenever a
new project appears.

Old chats: the `gecmis-import` skill converts web exports (ChatGPT, Claude, Gemini Takeout) and
`import-history.py` converts local CLI history (Claude Code, Gemini CLI, Antigravity, Codex, Copilot) into
monthly `daily/import-*.md` parts, locally, after an explicit consent gate (date range, exclude keywords,
preview). The vector sync excludes `daily/import-*` by default.

The evening compile takes at most 3 logs per run; a heavy user's archive is hundreds of parts, i.e. months.
Offer the night schedule: `beyin takvim` counts pending parts and prints "N per night, M per week, ≈ X
nights" (one machine measured ~4 min per part); `beyin takvim kur --gece N --saat 03:00 [--gunler 1-5]`
adds one crontab line tagged `# beyin-takvim` that runs `compile.py --max-calls N` with the install-time
`PATH` pinned (cron's bare `PATH` cannot find `claude`, a silent failure seen before). The line removes
itself when the queue is empty; each run logs to `.claude/scripts/.state/takvim.log`. The user picks the rate:
every part costs subscription quota, and a machine that is off at that hour simply skips a night.

---

## PHASE 6: Seed content and the knowledge base

Shipped: `Dashboard.md`, `knowledge/index.md`, `knowledge/log.md`, `📋 Templates/Note.md`, plus a
manual in `🛠️ 600-Arsenal/` for each installed module (`vektor.md`, `terminal.md`, `yz.md`, `indir.md` …,
measurements labelled as such). `daily/`, `knowledge/concepts/`, `knowledge/connections/` start
empty; the machine fills them.

---

## PHASE 7: Desktop launcher (Linux)

`kur.sh` writes (Linux only) `~/.local/share/applications/{{VAULT_NAME}}.desktop` (`xdg-open
"obsidian://open?vault={{VAULT_NAME}}"`, icon name `obsidian` from the system theme). It
works after the vault has been opened in Obsidian once ("Open folder as vault"). Say that.

---

## PHASE 8: Local vector memory (module `vektor`)

The first cut of this layer uploaded the vault to a cloud memory service; it was replaced on 2026-09-14
by a fully local layer, for privacy. Say this to
the user plainly: **nothing leaves the machine.** Embeddings come from Ollama on `127.0.0.1`
(`nomic-embed-text`, 274 MB, 768 dims), the store is `.claude/scripts/.state/vektor.npz`, chunks
are verbatim (no fact extraction: the compiler already does that). Finance (`🔐 400-Vault`), body
(`💪 700-Body`), inbox, `.claude`, `.obsidian` and `daily/import-*` are still excluded (`EXCLUDE`
at the top of `vektor_sync.py`) — a habit worth keeping even without a network.

```bash
V="{{VAULT_PATH}}"
# 1. Ollama, rootless (binary into ~/.local/bin), then the embedding model
curl -fsSL https://ollama.com/download/ollama-linux-amd64.tgz | tar -xz -C "$HOME/.local"     # bin/ollama + lib/ollama (~1 GB with GPU libs; this machine ran CPU-only fine)
ollama serve >/dev/null 2>&1 &  sleep 2;  ollama pull nomic-embed-text
# 2. user service so it survives logout; warm-up script keeps the model in RAM (cold load > hook budget)
cp "$HOME/.config/systemd/user/ollama.service.example" "$HOME/.config/systemd/user/ollama.service"   # installed by kur.sh (vektor); add taskset if the machine is shared
systemctl --user daemon-reload && systemctl --user enable --now ollama
# 3. python venv for numpy+httpx (folder name is historical)
python3 -m venv --without-pip "$V/.venv-mem0"            # python3-venv package absent → no ensurepip
curl -sS https://bootstrap.pypa.io/get-pip.py -o /tmp/get-pip.py && "$V/.venv-mem0/bin/python" /tmp/get-pip.py -q
"$V/.venv-mem0/bin/pip" install -q numpy "httpx>=0.28"
# 4. build the store, search
beyin sync --dry-run               # what would be indexed, how many chunks
beyin sync --full                  # measured on one machine: 82 files / 596 chunks in 13,9 s, CPU only
beyin ara "kurulum"                # search (0,2–0,3 s measured); falls back to grep if Ollama/venv/store missing
```

`beyin.env` knobs: `BEYIN_RECALL=1` turns on the prompt-time hook (`recall.sh`, timeout 6 s,
internal 4 s, fail-open, prompts ≥ 25 chars only); `BEYIN_TOPK`; `BEYIN_EMBED_MODEL` (changing it
invalidates the store → `beyin sync --full`); `BEYIN_VEKTOR_THRESHOLD=0.68` was measured on one
vault (relevant top hit 0,70–0,86, irrelevant max 0,67 — nomic's baseline is high, mem0's 0,20
means nothing here); a later 40-question frozen set on the same vault moved the package default to 0.70
(irrelevant injections 7/10 → 3/10, correct injections unchanged). Re-measure on the user's data with
`.claude/scripts/recall_olc.py` (question set template `.claude/eval/recall.jsonl.example`).
Turkish paraphrase recall is the weak spot (9/10 on keyword queries, misses reworded ones);
`bge-m3` is the multilingual alternative if that matters. Manual: `🛠️ 600-Arsenal/vektor.md`.

**Summaries on a local LLM?** Measured and rejected: a local 7B model for
summaries — 88,5 s, zero concrete numbers, repetitions; haiku 26,4 s with 9 numbers.

---

## PHASE 8b: Terminal workspace (module `terminal`, Linux)

What the user gets: `cc` opens zellij with a 70/30 split — shell on the left (start `claude`
there), `beyin-panel` on the right showing whichever file Claude last read or wrote, with the
touched line highlighted. On every write a floating diff pop-up (`delta`) opens top-right
**without stealing focus** and stays until the next prompt, the next write, or session end
(`BEYIN_POPUP_SN=N` in `beyin.env` closes it after N s instead). Auto mode makes Claude use `Bash`
(`cat`, `sed -i`, redirects) instead of Read/Edit/Write, so the hooks also match `Bash` and diff
every existing file named in the command (≤ 8 files, ≤ 2 MB each) before/after. No GUI, no root.

Pieces: hooks `panel-pre.sh` (copy before), `panel-post.sh` (state file + pop-up),
`panel-kapat.sh` (close pop-up), `_panel_yol.py` (hook JSON → file/line); `beyin-panel.sh`
(the pane, symlinked to `~/.local/bin/beyin-panel` by `kur.sh`); `terminal-kur.sh` downloads
zellij 0.45, bat, delta, starship and UbuntuMono Nerd Font into `~/.local` (idempotent, measured
32 s / ~60 MB); `terminal-geri-al.sh` reverts everything except the binaries and the font. The
hook wiring comes from the module's `settings.hooks.json` (PHASE 4.1); outside zellij the hooks only
write a state file and exit 0 (measured 65–82 ms per call).

```bash
V="{{VAULT_PATH}}"
"$V/.claude/scripts/terminal-kur.sh"                      # binaries + font
cat >> "${ZDOTDIR:-$HOME}/.zshrc" <<'EOF'
# >>> beyin terminal >>>  kılavuz: 🛠️ 600-Arsenal/terminal.md ; geri al: terminal-geri-al.sh
command -v starship >/dev/null 2>&1 && eval "$(starship init zsh)"
alias cc='zellij -l claude'
# <<< beyin terminal <<<
EOF
```

Then, by hand: set the terminal emulator's font to `UbuntuMono Nerd Font` (icons), pick any
colour theme — bat/delta use `ansi` and inherit the terminal palette. Check: `cc`, run `claude`
in the left pane, ask it to read a file → the right pane shows it; ask it to edit → pop-up,
focus stays in the left pane (`zellij action list-clients`). Codex/Antigravity don't fire the
panel; `beyin-panel <file> [line]` shows a file by hand. Manual: `🛠️ 600-Arsenal/terminal.md`.

---

### PHASE 8c: `bos-cekirdek`, free cores for heavy runs (module `bos-cekirdek`, Linux)

`$V/.claude/scripts/bos_cekirdek.py`, linked as `~/.local/bin/bos-cekirdek` (needs `psutil`). Several agent
sessions on one many-core box each start MPI/render jobs; without coordination they pile onto the same cores.
`bos-cekirdek N -- <cmd>` measures load, reads other sessions' reservations (`/dev/shm/bos-cekirdek/`) and
processes already pinned with `taskset`, picks N free cores (one NUMA node first) and execs the command bound to
them; inside, `mpirun` takes `--bind-to none`. `bos-cekirdek --durum` shows the map. Limit = `BOS_CEKIRDEK_SINIR`
→ `BEYIN_CPUSET` → the process's own affinity mask. Skip on a laptop.

## PHASE 9: Git the vault

`kur.sh` step 5: `git init`, refuse to commit if `settings.local.json` or any `.env` is staged,
first commit with an explicit `-c user.name/-c user.email` so a machine without a git identity does
not fail silently. **No remote by default.** Tell the user in one sentence what that means: version
history yes, backup no; adding a private remote is their decision.

---

## PHASE 10: Verify and first-run report

```bash
V="{{VAULT_PATH}}"
test -f "$V/CLAUDE.md" && echo "router ✓";  test -L "$V/AGENTS.md" && echo "AGENTS.md → CLAUDE.md ✓"
test -x "$V/.claude/hooks/global-wrap.sh" && echo "global wrapper ✓"
grep -q global-wrap.sh "$HOME/.claude/settings.json" && echo "global hooks wired ✓" || echo "🔴 ~/.claude/settings.json hook'ları yok"
test -f "$V/.claude/beyin.env" && echo "beyin.env ✓"
test -f "$V/🔮 850-Companion/Kurallar.md" && echo "kurallar ✓"
test -d "$V/daily" && test -d "$V/knowledge/concepts" && echo "makine katmanı ✓"
echo "sürüm $(cat "$V/.beyin-version")"
grep -rl '{{[A-Z_]*}}' "$V/CLAUDE.md" "$V/🔮 850-Companion" "$V/.claude/hooks" "$HOME/.local/bin/yz" "$HOME/.local/bin/beyin" 2>/dev/null && echo "🔴 çözülmemiş yer tutucu" || echo "yer tutucu ✓"
command -v yz >/dev/null && echo "yz ✓ (opsiyonel)";  command -v bos-cekirdek >/dev/null && python3 -c 'import psutil' 2>/dev/null && echo "bos-cekirdek ✓ (opsiyonel)";  test -x "$V/.venv-mem0/bin/python" && echo "vektör venv ✓ (opsiyonel)"
curl -sf -m 2 127.0.0.1:11434/api/tags >/dev/null && echo "ollama ✓ (opsiyonel)";  test -L "$HOME/.local/bin/beyin-panel" && command -v zellij >/dev/null && echo "terminal düzeni ✓ (opsiyonel)"
test -f "$HOME/.local/share/applications/$(basename "$V").desktop" && echo "launcher ✓"
```

Then the live test: open `claude` **in any project folder** (not only the
vault — that is the point of global hooks), talk, `/exit`, then poll up to 120 s for
`$V/daily/$(date +%F).md` containing `### Oturum`. Show the tail: the
first line of the entry must carry `**Proje:** <that folder> · **Harness:** claude` (patch
`origin`). If nothing appears: too short a conversation (`FLUSH_BOS`, correct behaviour) or
`python3` missing; run `beyin doktor`.

Report to the user, in Turkish:

- ✅ **Ne kuruldu:** vault, global hook'lar (her projeden tek vault'a), `beyin.env`, motor, ortağın kimliği,
  gece takvimi aracı, seçilen modüller (`.claude/moduller.txt`), launcher (Linux), git.
- 🗂️ **Eski sohbetler:** içe aktarıldıysa `beyin takvim` ile tahmini ve öneriyi göster.
- ▶️ **İlk çalıştırma:** Obsidian'da vault'u bir kez aç; herhangi bir projede `claude` çalıştır.
- ⏱️ **Dürüst zamanlama:** günlük log oturum kapanışında saniyeler içinde; bilgi derlemesi 18:00
  sonrası ilk kapanışta, günde bir kez, dakikalar sürebilir. `knowledge/` o gün boş kalabilir.
- 🔍 **Arama:** `beyin ara "<soru>"` (Ollama varsa anlamsal, yoksa grep). `beyin doktor` tanı için.
- 🔁 **Yönlendirme:** eşiği aşan işi `yz` alır; çıktının ilk satırını (`[yz: … → …, N s]`) kullanıcı
  hep görür. Antigravity'den `--from agy`.
- 💸 **Maliyet:** özet her oturumda küçük bir çağrı; derleme günde bir. `BEYIN_MODEL_RUNNER=antigravity`
  ile özetler Google kotasına gider. Anlamsal arama: yerel, ücretsiz.
- 🔒 **Gizlilik:** anlamsal arama ağa çıkmaz; özet/derleme seçilen CLI aboneliğinde çalışır. `visibility: private` ya da 🔒 başlık hatırlatma hook'una girmez (`vektor.md`).

---

## Credits

Beyin: Ersin Karabacak (COSAM), built and measured in daily research work since September 2026. The
knowledge-compilation idea follows Andrej Karpathy's LLM knowledge-base pattern
(https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f). Parts of the engine and the vault
skeleton derive from an MIT-licensed engine; the derived files and the original license are in `NOTICE`.

### Done.

You just gave someone a second brain that remembers without being asked — from every project
folder they work in, in whichever CLI they open. That is the whole point.
