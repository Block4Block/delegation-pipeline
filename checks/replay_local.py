"""Replays a proxy calibration on Inkling 2 Mini (MUSE_ENDPOINT=local), writing local-* files beside the proxy ones
(BIZ18: test both backends; the owner, 3 December). Run from this folder:  py -3 replay_local.py hostlines|update-notes"""
import os, sys
from pathlib import Path
os.environ["MUSE_ENDPOINT"] = "local"
name = sys.argv[1]
folder = Path(__file__).resolve().parent / name
src = (folder / "run.py").read_text(encoding="utf-8")
src = src.replace("'muse.txt'", "'local.txt'").replace('f"muse-{v}', 'f"local-{v}').replace('job="', 'job="local-')
src = src.replace("job='", "job='local-")
os.chdir(folder)
sys.argv = [str(folder / "run.py")] + sys.argv[2:]
exec(compile(src, str(folder / "run.py"), "exec"), {"__name__": "__main__", "__file__": str(folder / "run.py")})
