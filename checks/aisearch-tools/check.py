"""Shape check for explore/aisearch-tools.md: one section per project, each with the required parts."""
import re, sys, pathlib
t = pathlib.Path("explore/aisearch-tools.md").read_text(encoding="utf-8")
need = ["VelvetVoice", "ComfyUI-Steppe", "MiniMax H3"]
parts = ["What it does", "Fits this PC", "Install", "First test", "Use for Block4Block", "Risks", "Verdict"]
bad = []
secs = re.split(r"^## ", t, flags=re.M)[1:]
for n in need:
    s = next((x for x in secs if x.startswith(n)), None)
    if not s: bad.append(f"no '## {n}' section"); continue
    for p in parts:
        if f"### {p}" not in s: bad.append(f"{n}: no '### {p}'")
    if not re.search(r"### Verdict\s*\n+\s*(test now|test later|skip)\b", s, re.I): bad.append(f"{n}: verdict must start with test now / test later / skip")
if "## Order" not in t: bad.append("no '## Order' section")
print("\n".join(bad) or "OK"); sys.exit(1 if bad else 0)
