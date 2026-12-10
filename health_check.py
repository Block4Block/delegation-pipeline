"""Daily health check of the Block4Block machinery on this PC (BIZ25 a, 9 December 2026).

The owner chose it after a week (4 to 8 December) in which queue watchers had stopped and jobs failed with nobody
noticing. It only reads: the four queue watchers, the Task Scheduler jobs and the age of the newest server backup the
PC downloaded. It prints one line per problem, or "OK", and writes runs/health.json. The scheduled Claude task
"b4b-health-check" puts the problems into the Business queue's status line.

Usage: py -3 health_check.py
"""
import datetime as dt, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKUPS = Path(r"C:\B4B-Backups")
WATCHERS = {  # queue_watch.py --key, per Block4Block queue
    "Business": "block4block-business-9bbaa639",
    "Server": "block4block-server-sq1",
    "Marketing": "block4block-marketing-6347e0de",
    "Companion": "block4block-companion-game-3dc62bb1",
}
TASKS = {"Block4Block Muse jobs": 26, "B4B backup download": 26, "Lectern Muse playtests": 26}  # name: max hours since run
BACKUP_MAX_HOURS = 30  # the server backs up at 04:00 and the PC downloads at 10:00


def ps(cmd):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=60)
    return r.stdout


def watchers():
    lines = ps("Get-CimInstance Win32_Process -Filter \"Name like 'py%'\" | ForEach-Object { $_.CommandLine }")
    return [f"{q} queue watcher is not running" for q, key in WATCHERS.items()
            if not any("queue_watch.py" in l and key in l for l in lines.splitlines())]


def tasks():
    out = ps("Get-ScheduledTask | ForEach-Object { $i = $_ | Get-ScheduledTaskInfo; "
             "'{0}|{1}|{2}|{3}' -f $_.TaskName, $_.State, $i.LastRunTime.ToString('o'), $i.LastTaskResult }")
    seen, probs = {}, []
    for l in out.splitlines():
        p = l.split("|")
        if len(p) == 4:
            seen[p[0]] = p
    now = dt.datetime.now().astimezone()
    for name, hours in TASKS.items():
        if name not in seen:
            probs.append(f"Task Scheduler job '{name}' is missing")
            continue
        _, state, last, result = seen[name]
        if state == "Disabled":
            probs.append(f"Task Scheduler job '{name}' is disabled")
        if result not in ("0", "267009"):  # 267009 = still running
            probs.append(f"Task Scheduler job '{name}' last ended with code {result}")
        try:
            age = (now - dt.datetime.fromisoformat(last)).total_seconds() / 3600
            if age > hours:
                probs.append(f"Task Scheduler job '{name}' last ran {age:.0f} hours ago")
        except ValueError:
            probs.append(f"Task Scheduler job '{name}' has never run")
    return probs


def backup():
    files = sorted(BACKUPS.glob("b4b-*.tar.zst"), key=lambda f: f.stat().st_mtime) if BACKUPS.exists() else []
    if not files:
        return ["no server backup found in C:\\B4B-Backups"]
    age = (dt.datetime.now().timestamp() - files[-1].stat().st_mtime) / 3600
    return [f"newest server backup ({files[-1].name}) is {age:.0f} hours old"] if age > BACKUP_MAX_HOURS else []


def rulings():
    """Owner rulings that must not be undone (CLAUDE.md rule 8). BIZ27: Facts and Past mistakes in every spec,
    Qwen4's model-card sampling on our own server."""
    p = []
    tmpl = (HERE / "spec-template.md").read_text(encoding="utf-8")
    for h in ("## Facts", "## Past mistakes"):
        if h not in tmpl:
            p.append(f"BIZ27 undone: spec-template.md has no '{h}'")
    cmd = json.loads((HERE / "endpoint-local.json").read_text(encoding="utf-8")).get("start_cmd", [])
    for flag, val in (("--temp", "1.0"), ("--top-p", "0.95"), ("--top-k", "20")):
        if flag not in cmd or cmd[cmd.index(flag) + 1] != val:
            p.append(f"BIZ27 undone: endpoint-local.json start_cmd lacks {flag} {val}")
    return p


def main():
    probs = watchers() + tasks() + backup() + rulings()
    (HERE / "runs").mkdir(exist_ok=True)
    (HERE / "runs" / "health.json").write_text(json.dumps(
        {"checked_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "problems": probs}, indent=1),
        encoding="utf-8")
    print("\n".join(probs) if probs else "OK")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
