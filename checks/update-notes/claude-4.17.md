## Block4Block 4.17 (2 December): the lightning rods

- Since the 12 November 2025 config edit, `blacklisted-claim-blocks` held `EXPOSED_IGHTNING_ROD`, which is no block,
  so the plain and exposed lightning rods still cost one in your own claim while the other six were free. The
  Server Queue's daily rule-drift job found it. The owner made all eight Free in Claims (SQ82).
- Removed: only the typo line. Added: `LIGHTNING_ROD` and `EXPOSED_LIGHTNING_ROD`. Both stay on `no-loot-on-break`.
- breakbot checks both rods (35/35 on the 26.3 copy). The rule-drift job checks all eight rods every day.
- It ships with the next plugin install, as the owner chose.
