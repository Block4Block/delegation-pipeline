"""AI Host line drafts, round 3 (10 December): a montage of three deaths from silent footage (MK98), on a beat made
here; the Host reacts after the last one (the owner: the Host is in every Short). One backend per run (MUSE_ENDPOINT=local for Qwen4). Writes <backend>.txt."""
import json, os, sys, time
sys.path.insert(0, r'C:/Block4Block-website/delegation')
import muse_run
prompt = """You write the Host's two short spoken lines for an 11-second Block4Block YouTube Short. The Host is a cheerful,
confident presenter who plays the game; the game keeps humbling him. Lines are read by a text-to-speech voice.

How to write them (from improv comedy):
- The clip is the scene. Only "yes, and" what the frames below show. Never name anything that isn't listed.
- One unusual thing per Short. Heighten it one step: "if this is true, what else is true?" Heighten with logic,
  never by inventing facts.
- Be specific about what is visible (e.g. "a zombie in full copper armor", not "a zombie").
- React honestly, like a player who just saw it. Don't narrate what the picture already shows.
- A newcomer who has never played Block4Block must get the joke without knowing its rules (MK97, 10 December).
- Status: let the game lower the Host (he runs out, gets humbled), or lower the opponent. Never mock the viewer.
- The "reaction" sets up; the "close" is the button: its LAST word is the funny one. Both are said after the third
  death, over its "You Died!" screen.
- Each line: one full English sentence, at most 8 words, ending with . ! or ?. No puns for their own sake, no
  "every block costs a block", no hashtags, no emoji. Don't end a sentence on a verb when the next starts with
  out/up/off/in/on/over/back/away.

Facts (never contradict):
- Block4Block is Minecraft survival on a public server. Nothing here needs its special rules; don't mention them.
- All three deaths happened on one evening, 4 December, within about an hour (7:27 pm, 7:40 pm, 8:35 pm).
The Short "three deaths" (about 11 s, cut on a drum beat, no game sound; a big caption counts the deaths):
- 0.0-2.4 s: in a village, he is on fire (flames cover the bottom of the screen); a zombie hits him again and again.
- 2.4-3.0 s: red "You Died!" screen: "HasJamOn was slain by Zombie". Caption "1 ZOMBIE".
- 3.0-4.8 s: another village, daytime; a creeper walks up beside him while he looks around with a sword.
- 4.8-5.4 s: "You Died!": "HasJamOn was blown up by Creeper". Caption "2 CREEPER".
- 5.4-7.2 s: the Nether, dark red rock and lava; a magma cube bounces at him.
- 7.2 s on: "You Died!": "HasJamOn was slain by Magma Cube". Caption "3 MAGMA CUBE". The Host speaks from about
  7.5 s: the reaction (about 1.8 s), then the close (about 1.8 s), ending near 11 s.
Also give a hook: at most 4 words in capitals, true to the first frame and the whole Short.
Give 3 options. Answer with JSON only:
{"deaths": [{"hook": "...", "reaction": "...", "close": "...", "turn": "which words are the turn and why it's funny"}]}"""
t = time.time()
out = muse_run.ask(prompt, max_tokens=16000, timeout=900, job="ailines3-drafts", effort="low")
name = 'local' if os.environ.get('MUSE_ENDPOINT') == 'local' else 'muse'
open(f'{name}.txt', 'w', encoding='utf-8').write(out or '')
print(name, round(time.time() - t, 1), 's'); print(out)
