# Hook stdin JSON'ından (araç, dosya listesi, ipucu) çıkarır. panel-pre.sh / panel-post.sh kullanır.
# Bash için: komut metnindeki var olan dosya yollarını toplar (auto mode Read/Edit/Write yerine cat/sed kullanır).
import json, os, re, sys

MAX_DOSYA = 8
MAX_BOYUT = 2_000_000
OKUMA = re.compile(r'(^|[|;&]\s*)(cat|head|tail|bat|less|sed\s+-n|nl|wc)\b')

def bash_yollar(cmd, cwd):
    out = []
    for tok in re.findall(r'[~$A-Za-z0-9_./\-]+', cmd):
        if '/' not in tok and '.' not in tok:
            continue
        if tok.startswith('$'):
            continue
        p = os.path.expanduser(tok)
        if not os.path.isabs(p):
            p = os.path.join(cwd, p)
        p = os.path.normpath(p)
        if os.path.isfile(p) and os.path.getsize(p) <= MAX_BOYUT and p not in out:
            out.append(p)
        if len(out) >= MAX_DOSYA:
            break
    return out

def satir_ipucu(cmd):
    m = re.search(r"sed\s+-n\s+'?(\d+)", cmd) or re.search(r'--offset\s+(\d+)', cmd)
    return m.group(1) if m else "1"

try:
    d = json.load(sys.stdin)
except Exception:
    sys.exit(0)
t = d.get("tool_name", ""); i = d.get("tool_input", {}) or {}; cwd = d.get("cwd") or os.getcwd()
if t == "Bash":
    cmd = i.get("command", "") or ""
    yollar = bash_yollar(cmd, cwd)
    okuma = "1" if OKUMA.search(cmd) else "0"
    print("\t".join(["Bash", "|".join(yollar), okuma + ":" + satir_ipucu(cmd)]))
else:
    f = i.get("file_path", "") or i.get("notebook_path", "")
    hint = ""
    if t == "Read":
        hint = str(i.get("offset", 1) or 1)
    elif t == "Edit":
        ns = [l for l in (i.get("new_string", "") or "").splitlines() if l.strip()]
        hint = ns[0] if ns else ""
    print("\t".join([t, f, hint.replace("\t", " ")]))
