"""Update-notes calibration: Muse writes the docs/updates section for a plugin version from its diff and the facts.
    py -3 run.py 4.16 4.17   -> muse-<v>.md beside claude-<v>.md, timing in muse-<v>.json"""
import json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import muse_run
PROMPT = """You write Block4Block's plugin update notes (docs/updates/26.3.md). Block4Block is a Minecraft server where
breaking a block costs one of it; "Free in Claims" (`blacklisted-claim-blocks`) blocks cost nothing to break in your own
claim; `no-loot-on-break` blocks drop nothing.

Write the section for Block4Block {v}: a `## ` heading with the version, date and subject, then 3 to 6 bullets, at most
110 characters a line. Plain words for a non-specialist owner. Use only the facts and the diff below; invent nothing,
no numbers that aren't given. Name each owner ruling (SQxx) where it applies. List every config line the diff removes
and every one it adds (the root rule: a change lists its removals). Return only the Markdown section.

# Facts
{facts}

# Diff (code and config only)
```diff
{diff}
```"""
for v in sys.argv[1:]:
    p = PROMPT.format(v=v, facts=(HERE / f"facts-{v}.txt").read_text(encoding="utf-8"),
                      diff=(HERE / f"diff-{v}.patch").read_text(encoding="utf-8"))
    t = time.time()
    text = muse_run.ask(p, max_tokens=16000, timeout=600, job="calibrate-update-notes", effort="low")
    (HERE / f"muse-{v}.md").write_text(text, encoding="utf-8")
    (HERE / f"muse-{v}.json").write_text(json.dumps({"seconds": round(time.time() - t, 1), "chars": len(text)}))
    print(v, round(time.time() - t, 1), "s")
