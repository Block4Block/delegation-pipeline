## Block4Block 4.16 — 2 December: Free in Claims review

- Why: the owner asked to review every change since 1 November after raw copper and raw iron cost a block to break in their own claim. Raw copper, iron and gold and the resin block were never Free in Claims: not in any commit, and absent in the 19 and 25 November backups.
- Since 11 November the companion's claim counter (B4BClaimAssetCounter 1.7.4) counts them; that changes nothing about breaking.
- Owner rulings: SQ74-SQ77 make raw copper, raw iron, raw gold and resin blocks Free in Claims, like other storage blocks. SQ78 makes the 26.3 concrete slabs and stairs not Free in Claims: cost one and drop nothing everywhere. They had been made Free in Claims in 26.3 without asking the owner.
- Config adds (src/main/resources/config.yml, blacklisted-claim-blocks):
  "# The raw ore blocks and resin, like the other storage blocks (SQ74-SQ77, 2 December)"
  "- RAW_COPPER_BLOCK"
  "- RAW_IRON_BLOCK"
  "- RAW_GOLD_BLOCK"
  "- RESIN_BLOCK"
- Config removes (same list): "# 26.3: concrete slabs and stairs like concrete"; "- WHITE_CONCRETE_SLAB"; "- WHITE_CONCRETE_STAIRS"; "- ORANGE_CONCRETE_SLAB"; "- ORANGE_CONCRETE_STAIRS"; "- MAGENTA_CONCRETE_SLAB"; "- MAGENTA_CONCRETE_STAIRS"; "- LIGHT_BLUE_CONCRETE_SLAB"; "- LIGHT_BLUE_CONCRETE_STAIRS"; "- YELLOW_CONCRETE_SLAB"; "- YELLOW_CONCRETE_STAIRS"; "- LIME_CONCRETE_SLAB"; "- LIME_CONCRETE_STAIRS"; "- PINK_CONCRETE_SLAB"; "- PINK_CONCRETE_STAIRS"; "- GRAY_CONCRETE_SLAB"; "- GRAY_CONCRETE_STAIRS"; "- LIGHT_GRAY_CONCRETE_SLAB"; "- LIGHT_GRAY_CONCRETE_STAIRS"; "- CYAN_CONCRETE_SLAB"; "- CYAN_CONCRETE_STAIRS"; "- PURPLE_CONCRETE_SLAB"; "- PURPLE_CONCRETE_STAIRS"; "- BLUE_CONCRETE_SLAB"; "- BLUE_CONCRETE_STAIRS"; "- BROWN_CONCRETE_SLAB"; "- BROWN_CONCRETE_STAIRS"; "- GREEN_CONCRETE_SLAB"; "- GREEN_CONCRETE_STAIRS"; "- RED_CONCRETE_SLAB"; "- RED_CONCRETE_STAIRS"; "- BLACK_CONCRETE_SLAB"; "- BLACK_CONCRETE_STAIRS".
- Version bumps to 4.16 (pom.xml, plugin.yml); breakbot checks both paths on the 26.3 copy: 33 of 33 pass.