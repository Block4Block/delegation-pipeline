# Task: the Take style follows the face from landmarks

Kind: small fix + tests

## Goal
caricature.render places the Take style's warps with track(frames): the glasses matched against the first frame,
within 40 px. On moving footage the warps landed up to 200 px from the mouth (MK88, 9 December). Let render take
per-frame face landmarks and use face_offsets (already in voice-lab/face_offsets.py) for the offsets instead.

## Facts
- render(style, host_clip, wav, words, role, out, seed=7, beat_word=None) in voice-lab/caricature.py computes
  `offs = track(frames)`: an (N, 2) float32 array of dx, dy per frame, passed to style_take, style_syncro and
  style_cutout, which add it to the fixed positions L_EYE, R_EYE, MOUTH.
- face_offsets(points, ref=..., smooth=5) in voice-lab/face_offsets.py returns (N, 3): dx, dy, scale, with dx, dy
  relative to those same fixed positions (its default ref is L_EYE, R_EYE, MOUTH). points: one entry per frame, None
  or ((lx, ly), (rx, ry), (mx, my)) in the 720 px Host square.
- On the still face clip 2 the glasses tracker works and the owner approved the Take style there ("Take (Tex Avery)
  is best", 9 December): with no landmarks, nothing may change.

## Past mistakes
- 2026-12-09, face_offsets: the spec's prose and its examples disagreed; the examples were right. Here the tests are
  the contract.

## Files in scope
- voice-lab/caricature.py (edit)
- voice-lab/test_caricature_offsets.py (new)
Nothing else may change.

## Acceptance criteria
1. New function `frame_offsets(frames, points=None)` in caricature.py: with points None it returns track(frames)
   unchanged; with points it returns face_offsets(points)[:, :2] as float32 (N, 2). If len(points) differs from
   len(frames), raise ValueError.
2. render gains a keyword argument `points=None` and uses `offs = frame_offsets(frames, points)`. Nothing else in
   render or the styles changes.
3. Tests: points None gives exactly track's result (use small synthetic frames, e.g. 720x720 zeros with a bright
   rectangle at the glasses box, shifted per frame); points equal to the fixed positions shifted by (+30, -10) give
   about (30, -10) on every row; a length mismatch raises ValueError.
4. The test command below passes.

## Test command
```
py -3 -m pytest voice-lab/test_caricature_offsets.py voice-lab/test_face_offsets.py -q
```

## Reference example
caricature.track, the style to match (short, numpy, a docstring saying why):
```python
def track(frames, box=(180, 170, 560, 340), reach=40):
    """Where the glasses are in each frame, relative to the first (template matching): the feature positions follow."""
```

## Out of scope
ai_short.py, reading landmarks from video (MediaPipe), the scale column (later), the styles' drawing code.
