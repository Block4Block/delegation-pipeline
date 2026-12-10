"""Builds runs/dashboard-feed.json for the "Block4Block delegation activity" dashboard (owner's request, 3 December 2026).

Reads only what the delegation system already writes on this PC and writes one JSON file; it sends nothing anywhere.
A Claude routine uploads the file to the dashboard after the daily jobs. Run by hand with:  py -3 delegation\\dashboard_feed.py
"""
import datetime as dt
import glob
import json
import re
import subprocess
import urllib.request
from pathlib import Path

import claude_tokens

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"
OUT = RUNS / "dashboard-feed.json"
REPORT_DIRS = {
    "version-watch": Path("C:/Block4Block-website/_b4b-server-queue-work/muse-jobs/reports/version-watch"),
    "config-draft": Path("C:/Block4Block-website/_b4b-server-queue-work/muse-jobs/reports/config-draft"),
    "rule-drift": Path("C:/Block4Block-website/_b4b-server-queue-work/muse-jobs/reports/rule-drift"),
    "rule-check": Path("C:/Block4Block-website/business/marketing/muse/reports"),
}


# Three backends since 9 December: proxy (Muse Spark), local (Qwen4-35B-A3B on Unsloth's llama-server) and inkling
# (Inkling 2 Mini in Strata, the local backend until then; its old rows say "local").
def backend_of(model, given=None):
    m = (model or "").lower()
    if "inkling" in m:
        return "inkling"
    if "qwen" in m:
        return "local"
    return given or "proxy"


def job_name(j):
    """A run's id (20261209-110852-config-draft-26-4-local) as its task (config-draft-26-4)."""
    return re.sub(r"-local$", "", re.sub(r"^\d{8}-(\d{6}-)?", "", j))


def last_date(*texts):
    """The latest 2026-12-09 or 20261203 style date in the texts: the rules table's own column isn't kept up."""
    found = [re.sub(r"(\d{4})-?(\d{2})-?(\d{2})", r"\1-\2-\3", d) for t in texts
             for d in re.findall(r"\b20\d{2}-?\d{2}-?\d{2}\b", t or "")]
    return max(found) if found else ""


def jsonl(path):
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def calls_and_runs():
    calls, runs, logged_runs = [], [], set()
    for r in jsonl(RUNS / "usage.jsonl"):
        if r.get("kind") == "run":
            if not (r.get("input_tokens") or r.get("output_tokens")):
                continue  # logged before runs carried tokens: the run folder below gives them
            logged_runs.add(r.get("run"))
        calls.append({
            "at": r.get("at"), "day": (r.get("at") or "")[:10], "backend": backend_of(r.get("model"), r.get("backend")),
            "model": r.get("model"), "kind": r.get("kind"), "job": job_name(r.get("job") or r.get("run") or ""),
            "seconds": r.get("seconds"), "input_tokens": r.get("input_tokens") or 0,
            "cached_tokens": r.get("cached_tokens") or 0, "output_tokens": r.get("output_tokens") or 0,
            "ok": not r.get("empty") and not r.get("error"),
        })
    for d in sorted(p for p in RUNS.iterdir() if p.is_dir() and re.match(r"\d{8}-\d{6}-", p.name)):
        rid = d.name
        started = dt.datetime.strptime(rid[:15], "%Y%m%d-%H%M%S").isoformat()
        task = re.sub(r"-local$", "", rid[16:])
        report = (d / "report.md").read_text(encoding="utf-8") if (d / "report.md").exists() else ""
        line = lambda label: (re.search(rf"^- {re.escape(label)}[^:]*: (.+)$", report, re.M) or [None, ""])[1].strip()
        rounds = []
        for mj in sorted(d.glob("muse*.json"), key=lambda f: (len(f.stem), f.stem)):
            try:
                rounds.append(json.loads(mj.read_text(encoding="utf-8")))
            except ValueError:
                pass
        if not rounds:
            continue
        m = rounds[-1]
        b = re.search(r"^- Backend: (\w+)(?: \(([^)]*)\))?", report, re.M)
        model = next(iter(m.get("modelUsage") or {}), "") or (b[2] if b and b[2] else "")
        backend = backend_of(model, b[1] if b else None)
        tests = line("Tests")
        g = re.search(r"Gate: (NORMAL|DEEP) REVIEW", report)  # the gate line only: the report's other text names both
        gate = (g[1].lower() + " review") if g else (
            "normal review" if tests.startswith("PASS") and line("Outside the spec's scope") == "none" else "deep review")
        ms = sum(r.get("duration_ms") or 0 for r in rounds)
        timeout = re.search(r"timed out after (\d+) min", report)
        if timeout and not ms:
            ms = int(timeout[1]) * 60000  # a run cut off by the time limit logs no duration of its own
        runs.append({
            "run": rid, "started": started, "day": started[:10], "task": task, "track": "A",
            "backend": backend, "model": model, "rounds": len(rounds),
            "tests": "pass" if tests.startswith("PASS") else ("fail" if tests else "unknown"),
            "files_changed": line("Files changed") or "none", "outside_scope": line("Outside the spec's scope") or "none",
            "deleted": line("Files deleted") or "none", "turns": m.get("num_turns"),
            "minutes": round(ms / 60000, 1), "error": bool(m.get("is_error")), "gate": gate,
        })
        if rid not in logged_runs:
            for r in rounds:
                u = r.get("usage") or {}
                calls.append({
                    "at": started, "day": started[:10], "backend": backend, "model": model, "kind": "run",
                    "job": task, "seconds": round((r.get("duration_ms") or 0) / 1000, 1),
                    "input_tokens": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
                                    + (u.get("cache_creation_input_tokens") or 0),
                    "cached_tokens": u.get("cache_read_input_tokens") or 0, "output_tokens": u.get("output_tokens") or 0,
                    "ok": not r.get("is_error"),
                })
    verdicts = {}
    for v in jsonl(RUNS / "ledger.jsonl"):
        verdicts[v.get("run")] = v.get("verdict")
    for r in runs:
        r["verdict"] = verdicts.get(r["run"], "not scored")
    calls.sort(key=lambda c: c["at"] or "")
    return calls, runs


def daily():
    rows = []
    for r in jsonl(RUNS / "dual-ledger.jsonl"):
        if r.get("skipped"):
            rows.append({"day": r.get("day"), "backend": r.get("backend"), "job": "all jobs", "status": "skipped",
                         "seconds": None, "note": r["skipped"]})
        else:
            rows.append({"day": r.get("day"), "backend": r.get("backend"), "job": r.get("job"),
                         "status": "ok" if r.get("exit") == 0 else "failed", "seconds": r.get("seconds"),
                         "note": f"exit {r.get('exit')}"})
    return rows


def table_rows(md, header_start):
    lines = md.splitlines()
    for i, l in enumerate(lines):
        if l.startswith(header_start):
            heads = [h.strip() for h in l.strip("|").split("|")]
            out = []
            for row in lines[i + 2:]:
                if not row.startswith("|"):
                    break
                cells = [c.strip() for c in row.strip().strip("|").split("|")]
                out.append(dict(zip(heads, cells)))
            return out
    return []


def scores_and_kinds():
    md = (HERE / "DELEGATION_RULES.md").read_text(encoding="utf-8")
    scores = [{"job": r.get("Job"), "day": r.get("Day"), "better": r.get("Better"), "proxy": r.get("Proxy (Muse)"),
               "local": next((v for k, v in r.items() if k.startswith("Local")), ""), "note": r.get("Note"),
               # until 9 December "this PC" was Inkling 2 Mini; since then Qwen4
               "local_model": "inkling" if (r.get("Day") or "") < "2026-12-09" else "local"} for r in table_rows(md, "| Job |")]
    kinds = [{"kind": r.get("Kind"), "verdict": (r.get("Verdict") or "").strip("*"), "runs": r.get("Runs"),
              "pass_rate": r.get("Pass rate"), "last_scored": last_date(r.get("Last scored"), r.get("Note")), "note": r.get("Note")}
             for r in table_rows(md, "| Kind |")]
    return scores, kinds


def reports():
    rows = []
    for job, d in REPORT_DIRS.items():
        for f in glob.glob(str(d / "*.md")):
            name = Path(f).name
            m = re.match(r"(\d{8})-(\d{6})(-local)?\.md$", name)
            z = re.match(r"rule-check-(\d{4})-(\d{2})-(\d{2})T(\d{2})-(\d{2})-(\d{2})Z(-local)?\.md$", name)
            if m:
                at = dt.datetime.strptime(m[1] + m[2], "%Y%m%d%H%M%S").isoformat()
            elif z:  # rule-check names its reports in UTC; the dashboard shows this PC's time (UTC+8)
                at = (dt.datetime(*map(int, z.groups()[:6])) + dt.timedelta(hours=8)).isoformat()
            else:
                continue
            rows.append({"at": at, "day": at[:10], "job": job, "file": Path(f).name})
    rows.sort(key=lambda r: r["at"])
    return rows


def status(calls, runs, kinds):
    s = {"generated_at": dt.datetime.now().isoformat(timespec="seconds"), "scheduler_last_run": "never",
         "scheduler_result": "", "scheduler_next_run": "", "strata_running": False, "qwen_server_up": False}
    try:
        ps = ("$i = Get-ScheduledTask -TaskName 'Block4Block Muse jobs' | Get-ScheduledTaskInfo; "
              "'{0:s}|{1}|{2:s}' -f $i.LastRunTime, $i.LastTaskResult, $i.NextRunTime")
        last, res, nxt = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                                        timeout=30).stdout.strip().split("|")
        s["scheduler_last_run"] = "never" if last.startswith("1999") else last
        s["scheduler_result"] = {"0": "succeeded", "267011": "has not run yet", "267009": "running"}.get(res, f"code {res}")
        s["scheduler_next_run"] = nxt
    except Exception as e:  # noqa: BLE001 - the dashboard shows what it could not read
        s["scheduler_result"] = f"could not read: {e}"
    try:
        urllib.request.urlopen("http://127.0.0.1:8091/health", timeout=3)
        s["strata_running"] = s["qwen_server_up"] = True  # strata_running: the old page's name
    except Exception:  # noqa: BLE001
        pass
    s["kinds_calibrated"] = len(kinds)
    return [s]


def main():
    calls, runs = calls_and_runs()
    scores, kinds = scores_and_kinds()
    feed = {"calls": calls, "runs": runs, "daily": daily(), "scores": scores, "kinds": kinds, "reports": reports(),
            "status": status(calls, runs, kinds), "claude": claude_tokens.rows()}
    code = Path(__file__).read_text(encoding="utf-8")
    feed["meta"] = [{"label": "dashboard_feed.py", "value": code, "type": "code", "lang": "python"},
                    {"label": "Inputs", "value": "delegation/runs (usage.jsonl, run folders, dual-ledger.jsonl, "
                     "ledger.jsonl), DELEGATION_RULES.md, the four jobs' report folders, Task Scheduler, the Qwen4 server on port 8091, "
                     "Claude Code's Block4Block transcripts (token counts only, via claude_tokens.py)"}]
    OUT.write_text(json.dumps(feed, indent=1), encoding="utf-8")
    print(f"{OUT}: {len(calls)} calls, {len(runs)} runs, {len(feed['daily'])} daily rows, {len(scores)} scores, "
          f"{len(feed['reports'])} reports, {len(feed['claude'])} Claude token rows")


if __name__ == "__main__":
    main()
