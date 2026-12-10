import json, sys, time
sys.path.insert(0, r'C:/Block4Block-website/delegation')
import muse_run
vocab = json.load(open('vocab.json'))
words = [w for w in vocab if w.isalpha() and len(w) > 1 or w in ('a', 'i')]
prompt = f"""You write lines for the Host of Block4Block's YouTube Shorts: an "AI presenter" who insists he is a real person,
90s kids' commercial style (bright, loud, too happy, one idea per breath), general audience, no swearing.

The lines are cut together word by word from recordings, so EVERY word of every line must come from this list
(capitals and punctuation are free; "Block4Block" counts as block for block; "that's" is thats, "don't" is dont):
{', '.join(words)}

Facts (a line must never contradict them):
- Block4Block is Minecraft survival. Breaking a block costs one of that block (many blocks are free, so never say
  "every block costs a block").
- Lecterns make claims. A claim is 3x3 chunks, 48 by 48 blocks: never call a claim "a chunk" or "this chunk".
- In a claim, anyone can break blocks (raiding is legal and costs blocks); only members can place. Claims can be lost.
  Never say "nobody breaks a block here but me".
- The address is play.b4block.org (said: play dot b-four-block dot org).

Write 10 NEW lines (not these existing ones: "Look what I built!", "To break it, I pay a block.", "Try to break it now.",
"Block4Block! Now with blocks!", "Come play with me", "Achievement unlocked!", "Wait for it... here it comes.",
"I meant to do that.", "Too easy.", "No way! That's rare! Jackpot!"), two for each moment: death, kill, claim,
rule (breaking costs a block), and the end of a Short (an invitation to play).
Each line 2 to 8 words. Answer with JSON only: [{{"moment": "...", "line": "..."}}, ...]"""
t = time.time()
out = muse_run.ask(prompt, max_tokens=4000, timeout=300, job="hostline-drafts-calibration", effort="low")
open('muse.txt', 'w', encoding='utf-8').write(out or '')
print(round(time.time() - t, 1), 's'); print(out)
