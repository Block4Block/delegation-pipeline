# Task: the voice check reads digits as words

Kind: small fix + tests

## Goal
ai_short.pick compares each voice take's transcript with the script line through flat(text). Whisper writes numbers
as digits, so "within five seconds" heard as "within 5 seconds" scores 0.947 and every take of A Gracious Period
fails the 0.97 bar (9 December). flat should spell out digits as words before comparing.

## Facts
- flat(text) in voice-lab/ai_short.py lowercases and drops everything but a-z and 0-9. marked(text) uses flat too.
- Lines are short spoken English; numbers in them are small whole numbers (0 to 100 is plenty), sometimes with a
  thousands-free form like "5" or "20".

## Past mistakes
- 2026-12-09, face_offsets: the spec's prose and its examples disagreed; the tests are the contract.

## Way of working (code tasks)
Test first, one slice at a time (adapted from Matt Pocock's tdd skill, MIT):
1. Test only through the public interface named here: flat(text) in voice-lab/ai_short.py. Never test private
   helpers or internals.
2. For each behaviour in the acceptance criteria: write one failing test, run it and see it fail, then write only
   enough code to pass it. Then the next behaviour. Don't write all the tests first.
3. Expected values come from the spec or a worked example, never recomputed the way the code computes them.
4. No tidying or extra features beyond the criteria.
Leave this section out for tasks that aren't code.

## Files in scope
- voice-lab/ai_short.py (edit flat only, plus a small helper if needed)
- voice-lab/test_flat_numbers.py (new)
Nothing else may change. No new dependencies (no num2words).

## Acceptance criteria
1. flat("within 5 seconds") == flat("within five seconds").
2. flat("20 blocks") == flat("twenty blocks"); flat("21") == flat("twenty-one") == flat("twenty one").
3. flat("100") == flat("one hundred"); flat("0") == flat("zero").
4. Text without digits gives exactly the same result as before.
5. Tests for 1-4 in voice-lab/test_flat_numbers.py; importing ai_short must not run anything (it has a main guard).
6. The test command passes.

## Test command
```
py -3 -m pytest voice-lab/test_flat_numbers.py -q
```

## Out of scope
pick's thresholds, marked's punctuation handling, any other file.
