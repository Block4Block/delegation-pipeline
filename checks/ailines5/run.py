"""AI Host line drafts, round 5 (10 December): one Short from the owner's 10 December session, which has game sound.
One backend per run (MUSE_ENDPOINT=local for Qwen4). Writes <backend>.txt."""
import os, sys, time
sys.path.insert(0, r'C:/Block4Block-website/delegation')
import muse_run
prompt = """You write the Host's two short spoken lines for a 10-second Block4Block YouTube Shorts. The Host is a
cheerful, confident presenter who plays the game; the game keeps humbling him, or he wins and gloats a little. Lines
are read by a text-to-speech voice.

How to write them (from improv comedy):
- The clip is the scene. Only "yes, and" what the frames below show. Never name anything that isn't listed.
- One unusual thing per Short. Heighten it one step: "if this is true, what else is true?" Heighten with logic,
  never by inventing facts.
- Be specific about what is visible. React honestly, like a player who just saw it; don't narrate the picture.
- A newcomer who has never played Block4Block must get the joke without knowing its rules (MK97, 10 December).
- Status: let the game lower the Host, or lower the opponent. Never mock the viewer.
- The "reaction" sets up (said right after the moment); the "close" is the button: its LAST word is the funny one.
- Each line: one full English sentence, at most 8 words, ending with . ! or ?. No puns for their own sake, no
  "every block costs a block", no hashtags, no emoji. Don't end a sentence on a verb when the next starts with
  out/up/off/in/on/over/back/away.

Facts (never contradict):
- Block4Block is Minecraft survival on a public server, with game sound.
- "Clayment" is a Block4Block advancement: "Obtain clay from a Pillager, Ravager, Vindicator, Evoker, or Vex."
  Pillagers there can drop clay (a plain grey-blue lump of mud).

Short "clayment" (about 10 s, sunny savanna by a river):
- 0-1 s: a tall dark-wood pillager outpost tower stands across the river.
- 1-3 s: a pillager with a crossbow is right in front of him; he hits it with an iron axe, it flashes red.
- 3-5 s: a second pillager in a dirt ditch below; he chops it, it flashes red and dies in a puff of smoke.
- about 5 s: the toast "Advancement Made! Clayment" appears, chat: "HasJamOn has made the advancement [Clayment]".
The Host speaks from about 5.5 s: reaction (about 1.8 s), then close (about 1.8 s).
Also give a hook: at most 4 words in capitals, true to the first frame and the whole Short.
Give 3 options. Answer with JSON only:
{"clayment": [{"hook": "...", "reaction": "...", "close": "...", "turn": "..."}]}"""
t = time.time()
out = muse_run.ask(prompt, max_tokens=16000, timeout=900, job="ailines5-drafts", effort="low")
name = 'local' if os.environ.get('MUSE_ENDPOINT') == 'local' else 'muse'
open(f'{name}.txt', 'w', encoding='utf-8').write(out or '')
print(name, round(time.time() - t, 1), 's'); print(out)
