# Task: explore three AI tools for Block4Block marketing

Kind: research reading (facts from saved pages)

## Goal
Write explore/aisearch-tools.md: for each of three open-source tools, what it does, whether it fits this PC, how to
install it, a first test, and what it could do for Block4Block's marketing. Use only the saved pages and the facts
below; mark anything you infer as "(inferred)". Never invent numbers.

## Facts
- This PC: Windows 11, RTX 4070 Ti SUPER with 16 GB VRAM, 32 GB RAM, 24 CPU threads. ffmpeg is installed. ComfyUI is
  NOT installed. Python 3.13 is the default Python.
- The GPU is shared: Qwen4-35B-A3B (Unsloth Studio) holds most of the VRAM while it runs, and a daily delegation pass
  uses it in the morning. Any test must run when Studio is stopped, or fit beside it.
- Block4Block is a Minecraft Java server (breaking a block costs one of it; claims are lecterns). Marketing makes
  YouTube Shorts from gameplay recordings on the HasJamOn channel, with a Host voice-over. An AI-voice Short is on hold
  because its voice wasn't good enough; a voice spike called Haru is being tried. Thumbnails and the landing page
  (b4block.org) need art made from game screenshots.
- Rules: free, open-source tools only; no paid trials or services; paid perks are cosmetic. Nothing may pretend to be
  a real person's voice without their consent.

## Files in scope
- explore/aisearch-tools.md (new)
Nothing else may change.

## Acceptance criteria
1. One section per tool, headed exactly "## VelvetVoice", "## ComfyUI-Steppe", "## MiniMax H3", each with the
   sub-headings: What it does, Fits this PC, Install, First test, Use for Block4Block, Risks, Verdict.
2. "Fits this PC" gives the memory need from the saved page and compares it to 16 GB VRAM / 32 GB RAM, and says
   whether Studio must be stopped. MiniMax H3's model sizes come from minimax-h3-files.txt.
3. "Install" lists commands for Windows a non-specialist can copy, taken from the README (say where you adapted them).
   ComfyUI-Steppe and MiniMax H3 need ComfyUI first: say so.
4. "First test" is one small test that takes under 30 minutes, with what to look at to judge it.
5. "Verdict" starts with "test now", "test later" or "skip", then one sentence why.
6. A final "## Order" section ranks the tools to try, with one line each.
7. The license of each tool is named.
8. The test command below prints OK.

## Test command
```
py -3 checks/aisearch-tools/check.py
```

## Reference example
The level of detail and plain wording of business/aisearch-repos-2026-12-09.md's table rows, e.g.:
"Fast text-to-speech: voice cloning, voices described in text (emotion, pitch, speed), under 2.5 GB".

## Read-only folders
- C:/Block4Block-website/delegation/inputs/aisearch-tools

## Out of scope
Installing or running anything. Every other file.
