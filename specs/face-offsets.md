# Task: face offsets from landmarks (AI Host, MK88 follow-up)

Kind: pure function + tests

## Goal
The Take style (voice-lab/caricature.py) draws its cartoon warps at fixed positions measured on one still clip and
follows the face only by matching the glasses within 40 px. On moving footage the warps landed up to 200 px from the
mouth (MK88, 9 December). Write a pure function that turns per-frame face landmarks into per-frame offsets and scale
relative to those fixed positions, so the warps can follow the face. Wiring it into caricature.py is not this task.

## Facts
- The fixed positions, in the 720 px Host square: left eye (270, 254), right eye (455, 260), mouth (365, 420). They
  are the constants L_EYE, R_EYE and MOUTH in voice-lab/caricature.py.
- Input: a list with one entry per frame. An entry is None (no face found in that frame) or a tuple of three (x, y)
  points: left eye, right eye, mouth, in the same 720 px pixel space.
- Measured on the rotation clip: the mouth ranges from (247, 302) to (558, 417); the eye distance from about 114 px
  to about 170 px (fixed eye distance: about 185 px).
- caricature.py's current tracker smooths its offsets with a 5-frame moving mean (edge-padded) because "a jittery
  feature looks broken"; keep that behaviour.

## Past mistakes
- 2026-12-03, God game glb_stats(): the result was 2.4x longer than needed and over-defensive. Keep it short: no
  input validation beyond what the criteria ask.

## Files in scope
- voice-lab/face_offsets.py (new)
- voice-lab/test_face_offsets.py (new)
Nothing else may change.

## Acceptance criteria
1. `face_offsets(points, ref=((270, 254), (455, 260), (365, 420)), smooth=5)` returns a numpy float32 array of shape
   (N, 3): columns dx, dy, scale for each of the N input frames.
2. Scale is the frame's eye distance divided by the reference eye distance. dx, dy is where the frame's mouth is
   minus where the reference mouth would be after scaling the reference about the midpoint between the reference
   eyes and moving that midpoint onto the frame's eye midpoint. So a frame equal to ref gives (0, 0, 1), a frame
   equal to ref shifted by (+30, -10) gives (30, -10, 1), and a frame equal to ref scaled by 0.5 about the eye
   midpoint gives (0, 0, 0.5).
3. A None frame takes the previous frame's values; leading None frames take the first found frame's values. If no
   frame has a face, every row is (0, 0, 1).
4. Each column is smoothed with a moving mean of `smooth` frames, edge-padded, the way caricature.track does it, so
   the output length equals the input length. `smooth=1` means no smoothing.
5. Tests cover each case in criteria 2 to 4, including an empty list (returns shape (0, 3)).
6. The test command below passes.

## Test command
```
py -3 -m pytest voice-lab/test_face_offsets.py -q
```

## Reference example
The smoothing in caricature.track (voice-lab/caricature.py), to match:
```python
    o = np.array(out, np.float32)
    k = np.ones(5, np.float32) / 5                                  # steady: a jittery feature looks broken
    return np.stack([np.convolve(np.pad(o[:, j], 2, mode="edge"), k, "valid") for j in (0, 1)], 1)
```

## Out of scope
caricature.py, ai_short.py, anything that reads video or runs MediaPipe.
