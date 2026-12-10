# Task: config name checker

Kind: pure function + tests

## Goal
A small tool that lists every entry in Block4Block's config.yml block lists that isn't a Minecraft block, item or
entity name for a given version. A typo such as `EXPOSED_IGHTNING_ROD` does nothing in the plugin, so the version step
and the daily rule-drift job need to find them.

## Files in scope
- tools/config/config_names.py (new)
Nothing else may change.

## Acceptance criteria
1. `config_lists(config_text) -> dict[str, list[str]]`: every top-level `key:` that is followed by `  - NAME` lines,
   in file order, with its entries in file order (duplicates kept). Comment lines and trailing `# ...` comments are
   ignored. A top-level key with a value on its own line (`claim-width: 3`) or with no `- ` entries is not included.
2. `load_names(reports_dir) -> set[str]`: the upper-case names, without the `minecraft:` prefix, of every block in
   `<reports_dir>/blocks.json` (its keys) and every entry of the `minecraft:item` and `minecraft:entity_type` registries
   in `<reports_dir>/registries.json` (`["minecraft:item"]["entries"]`). No other registry.
3. `unknown(config_text, names, keys=None, allow=()) -> list[tuple[str, str]]`: `(key, NAME)` for each entry not in
   `names` and not in `allow`, in file order, each pair once. `keys`, when given, limits it to those lists.
4. Command line: `py -3 tools/config/config_names.py --config <config.yml> --reports <dir> [--allow NAME ...]` prints
   one `key: NAME` line per unknown pair and exits 1, or prints `All names known.` and exits 0. Standard library only.
5. The test command below passes, run from the repository root.

## Test command
```
py -3 C:/Block4Block-website/delegation/checks/config-names/check.py
```

## Reference example
How the daily rule-drift job reads the lists today (muse-jobs/musejobs.py), in the style wanted:
```python
def yaml_lists(config_text):
    """Top-level `key:` followed by `  - ITEM` lines, as Block4Block's config.yml writes its block lists."""
    lists, key = {}, None
    for line in config_text.splitlines():
        top = re.match(r"^([A-Za-z0-9_-]+):\s*(#.*)?$", line)
        if top:
            key = top.group(1)
            continue
        item = re.match(r"^\s+-\s+([A-Z0-9_]+)\b", line)
        if key and item:
            lists.setdefault(key, []).append(item.group(1))
        elif re.match(r"^\S", line):
            key = None
    return lists
```

## Read-only folders
- C:/Block4Block-website/_b4b-server-queue-work/vanilla-26.3/gen/out/reports

## Out of scope
config.yml itself, even entries that look wrong. Java code, the datapack, bots, other tools.
