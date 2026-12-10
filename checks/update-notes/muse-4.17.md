## 4.17 – 2 December – plain and exposed rods Free in Claims
- Found by the daily rule-drift job: since 12 November 2025 a typo line matched no block (SQ82).
- That typo left the plain and exposed rods costing one in your own claim; the other six were free.
- Owner ruling (SQ82): all eight lightning rods are Free in Claims.
- Config change (SQ82) removes this line:
  `- EXPOSED_IGHTNING_ROD`
  and adds these lines:
  `# The plain and exposed lightning rods: a typo (EXPOSED_IGHTNING_ROD) had left them out (SQ82, 2 December)`
  `- LIGHTNING_ROD`
  `- EXPOSED_LIGHTNING_ROD`
- breakbot passed 35/35 on the 26.3 offline copy; the rule-drift job now checks all eight rods every day.
- Ships with the next plugin install, as the owner chose.
