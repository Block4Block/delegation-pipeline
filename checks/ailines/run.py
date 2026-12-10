"""AI Host line drafts for two moments of the owner's 10 December session, on one backend (MUSE_ENDPOINT=local for
Qwen4). A new kind: free sentences checked by voice-lab/check_lines.py and against the Facts. Writes <backend>.txt."""
import json, os, sys, time
sys.path.insert(0, r'C:/Block4Block-website/delegation')
import muse_run
L = json.load(open(r'C:/Block4Block-website/business/marketing/voice-lab/lines.json', encoding='utf-8'))
examples = {k: {"reaction": v["reaction"], "close": v["close"]} for k, v in L.items() if not k.startswith('_')}
prompt = f"""You write two spoken lines for the Host of Block4Block's YouTube Shorts: a cheerful, slightly over-the-top
presenter who plays the game. The Host says a "reaction" at the moment and a "close" at the end. Each is a full,
proper English sentence or two that a viewer understands without knowing the game's rules. Style is welcome, nonsense
is not. At most 12 words per sentence; end with . ! or ?. Don't end a sentence on a verb when the next sentence starts
with out/up/off/in/on/over/back/away (the voice reads them as one phrasal verb).

Facts (a line must never contradict them; never say "every block costs a block"):
- Block4Block is Minecraft survival. Breaking a block normally costs one of that block.
- Crops (wheat, carrots, potatoes) are free to break anywhere.
- A claim is 3x3 chunks (48 by 48 blocks), made with a lectern. In a claim anyone can break blocks (raiding is legal
  and costs blocks); only its members can place. Never say "nobody breaks a block here but me".
- Emerald blocks are "Free in Claims": free to break inside your own claim. Anywhere else, breaking one costs an
  emerald block and drops nothing. Chests: the same.
- The address is play.b4block.org.

Owner-approved examples (the style to match): {json.dumps(examples, ensure_ascii=False)}

Past mistakes: a line once said breaking was free where it cost a block; another ended "free to break. Out here", which
the voice read as "break out".
MK96 (the owner, 10 December): a line called a mob a "zombie villager" when it wasn't, and said it "wandered into
my carrot farm" when the farm was barely on screen. Name only what the clip plainly shows; the cut must show the
payoff (the mob dying). A story told across cuts (farm, trade, emerald block) confused viewers: one clear shot per claim.

Moments:
1. "kill": in his own village, a zombie villager walks in among the farms and he kills it with a diamond axe; it drops
   rotten flesh.
2. "emeralds": he harvests carrots and potatoes, trades them with a farmer villager for emeralds, and crafts the
   emeralds into an emerald block that he keeps in his claim.

For each moment give 3 options. Answer with JSON only:
{{"kill": [{{"reaction": "...", "close": "...", "fact": "the fact it rests on"}}, ...], "emeralds": [...]}}"""
t = time.time()
out = muse_run.ask(prompt, max_tokens=16000, timeout=900, job="ailines-drafts", effort="low")
name = 'local' if os.environ.get('MUSE_ENDPOINT') == 'local' else 'muse'
open(f'{name}.txt', 'w', encoding='utf-8').write(out or '')
print(name, round(time.time() - t, 1), 's'); print(out)
