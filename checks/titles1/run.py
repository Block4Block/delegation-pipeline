"""YouTube Shorts title drafts, pair 1 (10 December; new kind, both backends until 5 pairs, BIZ27). The owner asked on
the Marketing queue (Anything else) for title ideas for both series in three patterns. Writes <backend>.txt."""
import os, sys, time
sys.path.insert(0, r'C:/Block4Block-website/delegation')
import muse_run
prompt = """You write YouTube Shorts titles for the channel HasJamOn, which posts two series:
- "Block4Block": the owner plays Block4Block, a public Minecraft Java survival server where breaking a block costs
  one of that block from your hotbar (stone to break stone), lecterns with a book claim a 48x48 area, and raiding other
  players' claims is allowed. Shorts show one moment: an advancement, a claim, a death, a kill, a story.
- "AI plays Minecraft": AI bots play Minecraft on the server and a clip shows what they did.

Last 28 days (the owner's numbers): 14,409 Shorts views, 25.8% stayed to watch overall. Block4Block rule titles got
1,000-1,427 views and up to 52.6% stayed. "AI plays Minecraft #Shorts" clips got under 350 views and 11-18% stayed.
Recent titles: "BREAKING BLOCKS COSTS BLOCKS | A Block for a Block", "BROKE IT FOR FREE | A Gracious Period",
"LOOK WHAT I GOT | Acquire Hardware", "I was slain by Zombie", "COPPER ZOMBIE | Block4Block #Shorts",
"Claiming my land with one lectern".

Shorts coming up (titles must fit what they show):
- A zombie dies and drops charcoal; the advancement "Wooden Brain" pops.
- He writes a sign "You Thief! You stole our Fishing Rod! Uncool." and hangs it over the chest.
- A pen packed wall to wall with cows; he feeds them and hearts pop everywhere.
- He claims his wheat farm with a lectern, then breaks his own wheat.
- He pays a stone block to break stone.

The owner's three patterns:
1. Question hook / myth test: a direct, testable question the clip answers by the end.
2. Relatable reaction: a short punchy line; the clip's action does the heavy lifting.
3. Comparison / before vs after: two stages, items or players head to head.

Rules: at most 50 characters; readable at a glance; no "#Shorts"; no clickbait the clip doesn't pay off; never claim
something not shown; a newcomer must understand it without knowing Block4Block's rules unless the title itself
explains the rule.

Give 9 titles for Block4Block (3 per pattern, each tied to one Short above or a general one) and 6 for AI plays
Minecraft (2 per pattern, general, since no specific AI clip is listed). Answer with JSON only:
{"block4block": [{"title": "...", "pattern": 1, "for": "which Short or general", "why": "..."}],
 "ai": [{"title": "...", "pattern": 1, "for": "general", "why": "..."}]}"""
t = time.time()
out = muse_run.ask(prompt, max_tokens=16000, timeout=900, job="titles1-drafts", effort="low")
name = 'local' if os.environ.get('MUSE_ENDPOINT') == 'local' else 'muse'
open(f'{name}.txt', 'w', encoding='utf-8').write(out or '')
print(name, round(time.time() - t, 1), 's'); print(out)
