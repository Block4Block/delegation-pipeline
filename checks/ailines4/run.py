"""AI Host line drafts, round 4 (10 December): two Shorts from the owner's 10 December session, which has game sound.
One backend per run (MUSE_ENDPOINT=local for Qwen4). Writes <backend>.txt."""
import os, sys, time
sys.path.insert(0, r'C:/Block4Block-website/delegation')
import muse_run
prompt = """You write the Host's two short spoken lines for each of two 10-second Block4Block YouTube Shorts. The Host is a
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
- In Block4Block, a lectern holding a book with "claim" and your name on it claims the land around it for you.
  That is shown on screen by the game's message "This chunk has now been claimed!".
- "Wooden Brain" is a Block4Block advancement: "Obtain Charcoal from a Zombie." Zombies there can drop charcoal.

Short 1, "claim" (about 10 s, daytime):
- 0-2 s: he stands by a wheat field with a small hay-bale hut; a lectern with a book is placed in front of it.
- about 2.5 s: chat shows "This chunk has now been claimed!" with "Members who can access this chunk: HasJamOn".
- 3-8 s: he walks into the wheat and starts breaking it with a pickaxe; wheat flies.
Short 2, "wooden brain" (about 10 s, night, in a village):
- 0-3 s: dark village path; a zombie comes at him between houses.
- 3-5 s: he hits it with a diamond axe; crit sparkles; it dies.
- about 5 s: the toast "Advancement Made! Wooden Brain" appears, chat: "HasJamOn has made the advancement [Wooden Brain]".
Also give each a hook: at most 4 words in capitals, true to the first frame and the whole Short.
Give 3 options per Short. Answer with JSON only:
{"claim": [{"hook": "...", "reaction": "...", "close": "...", "turn": "..."}], "wooden brain": [...]}"""
t = time.time()
out = muse_run.ask(prompt, max_tokens=16000, timeout=900, job="ailines4-drafts", effort="low")
name = 'local' if os.environ.get('MUSE_ENDPOINT') == 'local' else 'muse'
open(f'{name}.txt', 'w', encoding='utf-8').write(out or '')
print(name, round(time.time() - t, 1), 's'); print(out)
