# Task: <short name>

Kind: <the DELEGATION_RULES.md kind this belongs to, e.g. "pure function + tests">

## Goal
One or two sentences: what changes and why.

## Facts
Only the facts this task needs, each one checked, including the latest owner rulings that touch it (a fact left out
gets filled with a wrong guess: 9 December, both models called a tool the fix for a problem the owner had already
settled). Leave out facts that don't apply; a model grabs whatever is there.

## Past mistakes
Mistakes this kind of task has made before (from DELEGATION_RULES.md's note for the kind), each with what to do
instead. Write "none yet" for a new kind.

## Files in scope
- path/to/file.py (edit)
- path/to/test_file.py (new)
Nothing else may change.

## Acceptance criteria
1. ...
2. ...
3. The test command below passes.

## Test command
```
py -3 -m pytest tests/test_x.py -q
```

## Way of working (code tasks)
Test first, one slice at a time (adapted from Matt Pocock's tdd skill, MIT):
1. Test only through the public interface named here: <function or command and its inputs>. Never test private
   helpers or internals.
2. For each behaviour in the acceptance criteria: write one failing test, run it and see it fail, then write only
   enough code to pass it. Then the next behaviour. Don't write all the tests first.
3. Expected values come from the spec or a worked example, never recomputed the way the code computes them.
4. No tidying or extra features beyond the criteria.
Leave this section out for tasks that aren't code.

## Reference example
Prefer an output the owner approved. A short snippet in the style the result should have (real code from this repo, not pseudo-code). This guards against
quick "stick-figure" versions: the result should be at least this complete.

## Read-only folders
Optional. Folders outside the repo that Muse needs to read (input data, a checker). Folders named in the
test command are added by themselves. Muse can't read anything else outside its worktree.
- C:/path/to/folder

## Out of scope
What not to touch, even if it looks wrong.
