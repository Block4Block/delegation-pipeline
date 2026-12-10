"""prepare_local reports whether it started the server; main stops only what it started."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import muse_run


def _cfg(**over):
    cfg = {"base_url": "http://127.0.0.1:8091", "model": "qwen4-35b-a3b", "max_rounds": 1,
           "endpoint_name": "local",
           "start_cmd": ["llama-server.exe", "--port", "8091"]}
    cfg.update(over)
    return cfg


class _Resp:
    def __init__(self, body):
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return self._body


def _patch_common(monkeypatch, urlopen):
    monkeypatch.setattr(muse_run.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(muse_run, "gpu_busy", lambda: "")
    monkeypatch.setattr(muse_run.time, "sleep", lambda s: None)


def test_prepare_local_started_returns_true(monkeypatch):
    calls = {"n": 0}

    def fake_urlopen(*a, **k):
        calls["n"] += 1
        if calls["n"] == 1:
            raise ConnectionError("down")
        return _Resp(b"ok")

    _patch_common(monkeypatch, fake_urlopen)
    popped = []
    monkeypatch.setattr(muse_run.subprocess, "Popen",
                        lambda *a, **k: popped.append(a) or object())
    assert muse_run.prepare_local(_cfg()) is True
    assert len(popped) == 1


def test_prepare_local_already_up_returns_false(monkeypatch):
    _patch_common(monkeypatch, lambda *a, **k: _Resp(b"ok"))
    popped = []
    monkeypatch.setattr(muse_run.subprocess, "Popen",
                        lambda *a, **k: popped.append(a) or object())
    assert muse_run.prepare_local(_cfg()) is False
    assert popped == []


def test_prepare_local_no_start_cmd_returns_false(monkeypatch):
    def fail_urlopen(*a, **k):
        raise AssertionError("no health check without a start_cmd")

    _patch_common(monkeypatch, fail_urlopen)
    popped = []
    monkeypatch.setattr(muse_run.subprocess, "Popen",
                        lambda *a, **k: popped.append(a) or object())
    cfg = _cfg()
    del cfg["start_cmd"]
    assert muse_run.prepare_local(cfg) is False
    assert popped == []


def test_finish_stops_server_it_started(monkeypatch):
    monkeypatch.delenv("MUSE_KEEP_LOCAL", raising=False)
    stopped = []
    monkeypatch.setattr(muse_run, "stop_local", lambda cfg: stopped.append(cfg))
    cfg = _cfg()
    muse_run.finish_local(cfg, True)
    assert stopped == [cfg]


def test_finish_keeps_preexisting_server(monkeypatch):
    monkeypatch.delenv("MUSE_KEEP_LOCAL", raising=False)
    stopped = []
    monkeypatch.setattr(muse_run, "stop_local", lambda cfg: stopped.append(cfg))
    muse_run.finish_local(_cfg(), False)
    assert stopped == []


def test_finish_keep_env_keeps_server_it_started(monkeypatch):
    monkeypatch.setenv("MUSE_KEEP_LOCAL", "1")
    stopped = []
    monkeypatch.setattr(muse_run, "stop_local", lambda cfg: stopped.append(cfg))
    muse_run.finish_local(_cfg(), True)
    assert stopped == []


SPEC = """# Task

## Test command
```
py -3 -m pytest checks/test_local_server.py -q
```

## Files in scope
- muse_run.py (edit)
"""


def _run_main(monkeypatch, tmp_path, started, keep=None, fail=False):
    cfg = _cfg()
    repo = tmp_path / "repo"
    repo.mkdir()
    spec = tmp_path / "task.md"
    spec.write_text(SPEC, encoding="utf-8")
    monkeypatch.setattr(muse_run, "load_endpoint", lambda: cfg)
    monkeypatch.setattr(muse_run, "remote_guard", lambda *a: None)
    monkeypatch.setattr(muse_run, "read_dirs", lambda *a: [])
    monkeypatch.setattr(muse_run, "git", lambda *a, **k: "abc")
    if fail:
        def boom(*a, **k):
            raise RuntimeError("worktree failed")
        monkeypatch.setattr(muse_run, "add_worktree", boom)
    else:
        monkeypatch.setattr(muse_run, "add_worktree", lambda *a: None)
    monkeypatch.setattr(muse_run, "run_muse", lambda *a, **k: {})
    monkeypatch.setattr(muse_run, "verify",
                        lambda *a, **k: {"tests_exit": 0, "changed": [], "removed": [], "outside_scope": []})
    monkeypatch.setattr(muse_run, "write_report", lambda *a, **k: [])
    monkeypatch.setattr(muse_run, "log_usage", lambda **k: None)
    monkeypatch.setattr(muse_run, "prepare_local", lambda c: started)
    stopped = []
    monkeypatch.setattr(muse_run, "stop_local", lambda c: stopped.append(c))
    monkeypatch.setattr(muse_run, "RUNS", tmp_path / "runs")
    if keep is None:
        monkeypatch.delenv("MUSE_KEEP_LOCAL", raising=False)
    else:
        monkeypatch.setenv("MUSE_KEEP_LOCAL", keep)
    return cfg, stopped, ["--repo", str(repo), "--spec", str(spec)]


def test_main_stops_server_it_started(monkeypatch, tmp_path):
    cfg, stopped, argv = _run_main(monkeypatch, tmp_path, started=True)
    muse_run.main(argv)
    assert stopped == [cfg]


def test_main_keeps_preexisting_server(monkeypatch, tmp_path):
    _, stopped, argv = _run_main(monkeypatch, tmp_path, started=False)
    muse_run.main(argv)
    assert stopped == []


def test_main_keep_env_keeps_server(monkeypatch, tmp_path):
    _, stopped, argv = _run_main(monkeypatch, tmp_path, started=True, keep="1")
    muse_run.main(argv)
    assert stopped == []


def test_main_stops_server_it_started_on_error(monkeypatch, tmp_path):
    import pytest
    cfg, stopped, argv = _run_main(monkeypatch, tmp_path, started=True, fail=True)
    with pytest.raises(RuntimeError):
        muse_run.main(argv)
    assert stopped == [cfg]


def test_ask_stops_server_it_started(monkeypatch):
    """10 December: ask() started Qwen4 for the line drafts and left 15 GB loaded, blocking TBDub."""
    cfg = _cfg()
    stopped = []
    monkeypatch.setattr(muse_run, "prepare_local", lambda c: True)
    monkeypatch.setattr(muse_run, "stop_local", lambda c: stopped.append(c))
    monkeypatch.setattr(muse_run, "log_usage", lambda **k: None)
    monkeypatch.setattr(muse_run.urllib.request, "urlopen",
                        lambda *a, **k: _Resp(b'{"content": [{"type": "text", "text": "hi"}], "usage": {}}'))
    monkeypatch.delenv("MUSE_KEEP_LOCAL", raising=False)
    assert muse_run.ask("q", cfg=cfg) == "hi"
    assert stopped == [cfg]
