## 4.17 — 2 December — Plain and exposed lightning rods are Free in Claims

- Since 12 November 2025, `EXPOSED_IGHTNING_ROD` was in the Free in Claims list but matched no block.
- The plain and exposed lightning rods still cost one in your own claim; the other six were free.
- Owner ruling SQ82: all eight lightning rods are Free in Claims. Shipping with the next plugin install, as you chose.
- breakbot passed 35/35 on the 26.3 offline copy; the daily rule-drift job now checks all eight rods daily.
- Config lines removed:
  - `  - EXPOSED_IGHTNING_ROD`
- Config lines added:
  - `  # The plain and exposed lightning rods: a typo (EXPOSED_IGHTNING_ROD) had left them out (SQ82, 2 December)`
  - `  - LIGHTNING_ROD`
  - `  - EXPOSED_LIGHTNING_ROD`