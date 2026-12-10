# Task: muse_run stops the local model server it started

Kind: small fix + tests

## Goal
After a run on the local backend (MUSE_ENDPOINT=local), muse_run.py leaves Qwen4's llama-server running: on
9 December it held 24 GB of system memory after the run ended. muse_run should stop the server when the run started
it, and leave it alone when it was already running before.

## Facts
- prepare_local(cfg) in muse_run.py starts the server only when cfg has a start_cmd and the server doesn't already
  answer on cfg["base_url"] + "/health"; stop_local(cfg) stops it (matched by port). Both exist already.
- main() calls prepare_local(cfg) once, before the worktree is made, then runs Muse and its check rounds and returns
  run_dir. ask() also calls prepare_local; daily-jobs.ps1 stops the server itself after the daily jobs, so ask() must
  not stop it.
- The proxy endpoint has no start_cmd: nothing may change for it.

## Past mistakes
none yet

## Files in scope
- muse_run.py (edit)
- checks/test_local_server.py (new)
Nothing else may change.

## Acceptance criteria
1. prepare_local returns True when it started the server, and False when there is no start_cmd or the server
   already answered. Its other behaviour (the GPU refusal, the 15-minute wait) is unchanged.
2. main() stops the server with stop_local(cfg) after the run, including when the run raises, but only when
   prepare_local returned True and the environment variable MUSE_KEEP_LOCAL is not set to "1".
3. ask() is unchanged apart from ignoring the new return value.
4. checks/test_local_server.py tests criteria 1 and 2 with pytest's monkeypatch (no real server, no network, no
   sleeping): started -> True, already up -> False, no start_cmd -> False, and a main()-level or helper-level test
   that stop_local is called once when started and not called when already up or when MUSE_KEEP_LOCAL=1.
   Put the stop decision in a small helper if that makes it testable.
5. The test command below passes.

## Test command
```
py -3 -m pytest checks/test_local_server.py -q
```

## Reference example
stop_local in muse_run.py, the style to match (short, a docstring saying why):
```python
def stop_local(cfg):
    """Stop the server prepare_local started (matched by its port), giving the card back."""
```

## Out of scope
daily-jobs.ps1, calibrate.py, endpoint files, ask()'s behaviour.
