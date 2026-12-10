"""Acceptance check for the config-names task (Server Queue calibration, 3 December). Run from the repo root:
    py -3 C:/Block4Block-website/delegation/checks/config-names/check.py
Imports tools/config/config_names.py from the current folder and tests it on fixtures and on the real config."""
import importlib.util, json, subprocess, sys, tempfile
from pathlib import Path

REPORTS = Path("C:/Block4Block-website/_b4b-server-queue-work/vanilla-26.3/gen/out/reports")
MOD = Path.cwd() / "tools" / "config" / "config_names.py"
spec = importlib.util.spec_from_file_location("config_names", MOD)
cn = importlib.util.module_from_spec(spec); spec.loader.exec_module(cn)
fails = []

def check(name, got, want):
    if got != want:
        fails.append(f"{name}: got {got!r}, want {want!r}")

CONFIG = """# top comment
claim-width: 3
blacklisted-claim-blocks:
  # copper rods (SQ82)
  - LIGHTNING_ROD
  - EXPOSED_IGHTNING_ROD   # typo on purpose
  - STONE
  - STONE
no-loot-on-break:
  - STONE
  - ITEM_FRAME
  - BED
other-setting: true
blacklisted-blocks:
  - ZOMBIE
  - NOT_A_THING
"""
lists = cn.config_lists(CONFIG)
check("config_lists keys", list(lists), ["blacklisted-claim-blocks", "no-loot-on-break", "blacklisted-blocks"])
check("config_lists entries", lists["blacklisted-claim-blocks"], ["LIGHTNING_ROD", "EXPOSED_IGHTNING_ROD", "STONE", "STONE"])

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "blocks.json").write_text(json.dumps({"minecraft:lightning_rod": {}, "minecraft:stone": {}}))
    (d / "registries.json").write_text(json.dumps({
        "minecraft:item": {"entries": {"minecraft:stone": {}, "minecraft:item_frame": {}}},
        "minecraft:entity_type": {"entries": {"minecraft:zombie": {}, "minecraft:item_frame": {}}},
        "minecraft:biome": {"entries": {"minecraft:not_a_thing": {}}}}))
    names = cn.load_names(d)
    check("load_names", sorted(names), ["ITEM_FRAME", "LIGHTNING_ROD", "STONE", "ZOMBIE"])
    check("unknown", cn.unknown(CONFIG, names),
          [("blacklisted-claim-blocks", "EXPOSED_IGHTNING_ROD"), ("no-loot-on-break", "BED"),
           ("blacklisted-blocks", "NOT_A_THING")])
    check("unknown allow", cn.unknown(CONFIG, names, allow={"BED"}),
          [("blacklisted-claim-blocks", "EXPOSED_IGHTNING_ROD"), ("blacklisted-blocks", "NOT_A_THING")])
    check("unknown keys", cn.unknown(CONFIG, names, keys=["no-loot-on-break"]), [("no-loot-on-break", "BED")])
    cfg = d / "config.yml"; cfg.write_text(CONFIG)
    r = subprocess.run([sys.executable, str(MOD), "--config", str(cfg), "--reports", str(d)], capture_output=True, text=True)
    check("cli exit with unknown", r.returncode, 1)
    check("cli lines", r.stdout.strip().splitlines(),
          ["blacklisted-claim-blocks: EXPOSED_IGHTNING_ROD", "no-loot-on-break: BED", "blacklisted-blocks: NOT_A_THING"])
    r = subprocess.run([sys.executable, str(MOD), "--config", str(cfg), "--reports", str(d), "--allow", "BED",
                        "EXPOSED_IGHTNING_ROD", "NOT_A_THING"], capture_output=True, text=True)
    check("cli exit clean", r.returncode, 0)
    check("cli clean line", r.stdout.strip(), "All names known.")

real = Path.cwd() / "src" / "main" / "resources" / "config.yml"
r = subprocess.run([sys.executable, str(MOD), "--config", str(real), "--reports", str(REPORTS)], capture_output=True, text=True)
lines = r.stdout.strip().splitlines()
check("real config: typo-free lightning rods", [l for l in lines if "IGHTNING" in l and "LIGHTNING" not in l], [])
check("real config: every line is key: NAME", [l for l in lines if l.count(": ") != 1], [])
check("real config: legacy BED found", "blacklisted-blocks: BED" in lines, True)
check("real config: ITEM_FRAME is known (an item)", any(l.endswith(": ITEM_FRAME") for l in lines), False)

print("\n".join(fails) or "PASS")
sys.exit(1 if fails else 0)
