"""AI Host line drafts, round 2 (10 December): the improv rules (business/marketing/research/improv-scripting-2026-12-10.md)
and frame lists instead of my summary. One backend per run (MUSE_ENDPOINT=local for Qwen4). Writes <backend>.txt."""
import json, os, sys, time
sys.path.insert(0, r'C:/Block4Block-website/delegation')
import muse_run
prompt = """You write the Host's two short spoken lines for a 9-second Block4Block YouTube Short. The Host is a cheerful,
confident presenter who plays the game; the game keeps humbling him. Lines are read by a text-to-speech voice.

How to write them (from improv comedy):
- The clip is the scene. Only "yes, and" what the frames below show. Never name anything that isn't listed.
- One unusual thing per Short: a consequence of the server's rule. Heighten it one step: "if this is true, what else is
  true?" Heighten with logic, never by inventing facts.
- Be specific about what is visible (e.g. "a zombie in full copper armor", not "a zombie").
- React honestly, like a player who just saw it. Don't narrate what the picture already shows.
- A newcomer who has never played Block4Block must get the joke without knowing its rules (MK97, 10 December).
- Status: let the game lower the Host (he runs out, gets humbled), or lower the opponent. Never mock the viewer.
- The "reaction" (said early, over the action) sets up; the "close" (said over the payoff frame) is the button: its
  LAST word is the funny one.
- Each line: one full English sentence, at most 8 words, ending with . ! or ?. No puns for their own sake, no
  "every block costs a block", no hashtags, no emoji. Don't end a sentence on a verb when the next starts with
  out/up/off/in/on/over/back/away.

Facts (never contradict):
- Block4Block is Minecraft survival. Breaking a block costs one of that block, taken from your hotbar.
- Mining stone drops cobblestone, but the cost is paid in stone.
- If you have none of that block in your hotbar, you can't break it: the game says
  "Spend STONE from your hotbar to break this!"
- Crops are free to break. Mobs are not blocks: killing them costs nothing.

Short A, "stone" (9.6 s, one cave, one continuous action):
- 0.0-5.0 s: he mines stone walls in a dark cave with a pickaxe. In the hotbar, the stone stack counts down
  15, 14, ... 3 while the cobblestone stack counts up 30 ... 42. A zoomed box shows the two counters.
- 5.1-6.6 s: he keeps mining; stone 3, 2, 1, then the slot is empty.
- 7.1-9.6 s: he swings at more stone; it won't break; red-and-green text: "Spend STONE from your hotbar to break this!"
- The reaction is said at about 2.8-4.8 s; the close at about 5.2-7.2 s, landing on the empty slot and the message.

Short B, "copper" (8 s, one village path, continuous):
- 0.0-2.5 s: a zombie wearing full copper armor (helmet, chestplate, leggings, boots) walks at him across a dirt path
  between village houses. He holds a diamond axe.
- 2.5-6.5 s: he hits it with the diamond axe again and again; it flashes red; the copper armor stays on.
- 7.2 s: it dies in a puff of white smoke and drops items. Freeze on the smoke.
- The reaction is said at about 2.8-4.6 s; the close at about 5.0-7.2 s, landing on the death.

Also give a hook for each: at most 4 words in capitals, true to the first frame.

For each Short give 3 options. Answer with JSON only:
{"stone": [{"hook": "...", "reaction": "...", "close": "...", "turn": "which words are the turn and why it's funny"}],
 "copper": [...]}"""
t = time.time()
out = muse_run.ask(prompt, max_tokens=16000, timeout=900, job="ailines2-drafts", effort="low")
name = 'local' if os.environ.get('MUSE_ENDPOINT') == 'local' else 'muse'
open(f'{name}.txt', 'w', encoding='utf-8').write(out or '')
print(name, round(time.time() - t, 1), 's'); print(out)
