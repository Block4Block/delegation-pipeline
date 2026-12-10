"""AI Host line drafts, round 6 (10 December, Qwen4 only: it won the kind 3-1-1): one Short from the owner's 10 December session, which has game sound.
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
- Block4Block is Minecraft survival on a public server, with game sound. Raiding other players' bases is allowed there.

Short "thief" (about 9.5 s, inside the Host's own small wooden hut, daytime):
- This is his base, with his teammate, the player sisigmagirl. Someone stole their fishing rod from this chest.
  Nothing else about the thief is known: don't name or describe them.
- 0-3 s: sisigmagirl stands by a chest in the hut; he takes out an oak sign.
- 3-6 s: the sign editor, typed fast: "You Thief! / You stole our / Fishing Rod! / Uncool."
- 6-9.5 s: the sign hangs on the wall right above the chest, sisigmagirl next to it.
The Host speaks from about 6 s.

Short "cows" (about 10 s, a farm, daytime):
- 0-2.5 s: a fenced cow pen so packed with cows you can't see the ground: dozens of them.
- 2.5-5.3 s: he climbs in among them holding wheat (sped up).
- 5.3-10 s: he feeds them wheat; red love hearts pop over the cows all around him; cows everywhere, wall to wall.
The Host speaks from about 5.3 s.
Each: reaction (about 1.8 s), then close (about 1.8 s).
Also give each a hook: at most 4 words in capitals, true to the first frame and the whole Short.
Give 3 options per Short. Answer with JSON only:
{"thief": [{"hook": "...", "reaction": "...", "close": "...", "turn": "..."}], "cows": [...]}"""
t = time.time()
out = muse_run.ask(prompt, max_tokens=16000, timeout=900, job="ailines6-drafts", effort="low")
name = 'local' if os.environ.get('MUSE_ENDPOINT') == 'local' else 'muse'
open(f'{name}.txt', 'w', encoding='utf-8').write(out or '')
print(name, round(time.time() - t, 1), 's'); print(out)
