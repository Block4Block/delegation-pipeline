"""Spec paths resolve the same from any folder; --pair starts both backends with absolute paths (10 December:
three Qwen4 runs never started because a relative path was given from the wrong folder)."""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import muse_run

SPEC = Path(muse_run.__file__).resolve().parent / "specs" / "pick-reaction.md"


def test_spec_found_from_another_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for given in ("delegation/specs/pick-reaction.md", "specs/pick-reaction.md", "pick-reaction.md", "pick-reaction", str(SPEC)):
        assert muse_run.resolve_spec(given) == SPEC


def test_missing_spec_says_so(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    try:
        muse_run.resolve_spec("no-such-spec.md")
    except SystemExit as e:
        assert "no-such-spec" in str(e)
    else:
        raise AssertionError("a missing spec must stop the run")


def test_pair_commands_are_absolute(tmp_path):
    cmds = muse_run.pair_commands(str(tmp_path), "pick-reaction", "HEAD")
    assert [env.get("MUSE_ENDPOINT") for _, env in cmds] == [None, "local"]
    for argv, _ in cmds:
        assert Path(argv[1]).is_absolute() and Path(argv[argv.index("--spec") + 1]).is_absolute()
        assert Path(argv[argv.index("--repo") + 1]).is_absolute()
