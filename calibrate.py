"""Phase 1: side-by-side calibration of Muse (Track A) against Claude (Track B) on the same spec.

    py -3 delegation/calibrate.py start   --repo <repo> --spec <spec.md> --kind "<task kind>" [--dry-run]
    (Track A starts in the background; Claude does Track B in the printed worktree at the same time, without
     looking at Track A)
    py -3 delegation/calibrate.py compare --run <id>      (waits for Track A if it is still running)
    py -3 delegation/calibrate.py record  --run <id> --verdict delegate|review-closely|keep --note "why"

The backend (MUSE_ENDPOINT: proxy or local) is fixed at start and used again by compare and record, so a kind is
scored per backend (BIZ18).
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path

import muse_run as mr

LEDGER = mr.RUNS / "ledger.jsonl"
RULES = mr.HERE / "DELEGATION_RULES.md"
MARK = "<!-- calibrate.py record appends rows above this line -->"
SEP = "|---|---|---|---|---|---|"


def start(a):
    cfg = mr.load_endpoint()
    spec_text = Path(a.spec).read_text(encoding="utf-8")
    test_cmd, scope = mr.test_command(spec_text), mr.files_in_scope(spec_text)
    if not scope:
        sys.exit("The spec lists no files under '## Files in scope'.")
    run_id = mr.new_run_id(a.spec)
    run_dir = mr.RUNS / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    repo = str(Path(a.repo).resolve())
    base = mr.git(repo, "rev-parse", "HEAD")
    wt_b, branch_b = run_dir / "wt-B", f"claude/{run_id}-B"
    (run_dir / "calibration.json").write_text(json.dumps(
        {"kind": a.kind, "backend": cfg["endpoint_name"], "model": cfg["model"], "base": base, "repo": repo,
         "wt_A": str(run_dir / "wt-A"), "wt_B": str(wt_b), "branch_B": branch_b, "test_cmd": test_cmd,
         "scope": scope}, indent=2), encoding="utf-8")
    if a.dry_run:
        mr.main(["--repo", repo, "--spec", a.spec, "--run-id", run_id, "--track", "A", "--base", base, "--dry-run"])
        return
    mr.add_worktree(repo, wt_b, branch_b, base)
    # Track A runs in its own process, so Claude does Track B at the same time (the owner's "in parallel").
    log = open(run_dir / "track-A.log", "w", encoding="utf-8")
    flags = (0x00000008 | 0x00000200 | 0x08000000) if sys.platform == "win32" else 0  # detached, own group, no window
    p = subprocess.Popen([sys.executable, str(mr.HERE / "muse_run.py"), "--repo", repo, "--spec", str(Path(a.spec).resolve()),
                          "--run-id", run_id, "--track", "A", "--base", base],
                         stdout=log, stderr=subprocess.STDOUT, creationflags=flags, cwd=str(mr.HERE))
    (run_dir / "track-A.pid").write_text(str(p.pid))
    print(f"Track A (Muse, {cfg['endpoint_name']}) is running in the background: {run_dir / 'track-A.log'}"
          f"\nTrack B (Claude): implement {run_dir / 'spec.md'} in {wt_b} now. Do not open wt-A or report-A.md."
          f"\nThen: py -3 delegation/calibrate.py compare --run {run_id}")


def compare(a):
    run_dir = mr.RUNS / a.run
    cal = json.loads((run_dir / "calibration.json").read_text(encoding="utf-8"))
    os.environ["MUSE_ENDPOINT"] = "" if cal.get("backend", "proxy") == "proxy" else cal["backend"]
    deadline = time.time() + a.wait * 60
    while not (run_dir / "report-A.md").exists():
        if time.time() > deadline:
            sys.exit(f"Track A has not finished yet ({run_dir / 'track-A.log'}). Run compare again later.")
        time.sleep(20)
    cfg = mr.load_endpoint()
    checks_b = mr.verify(cal["repo"], cal["base"], cal["wt_B"], cal["test_cmd"], cal["scope"], run_dir, "-B")
    (run_dir / "checks-B.json").write_text(json.dumps(checks_b, indent=2), encoding="utf-8")
    prompt = f"""Two implementations of the same spec. diff-A.patch is yours (Track A); diff-B.patch is the reference
baseline (Track B). tests-A.txt and tests-B.txt are their test runs. spec.md is the spec.

Report honestly, as a list under each heading:
## Where A fell short of B
## Edge cases A missed
## Where A is better than B (only with a concrete reason)
## Acceptance criteria: A vs B (MET / NOT MET for each)
## Verdict suggestion: delegate, review-closely or keep, and why"""
    result = mr.run_muse(cfg, run_dir, prompt, ["Read", "Glob", "Grep"], run_dir / "muse-compare.json")
    (run_dir / "muse-compare.md").write_text(str(result.get("result", "(no result)")), encoding="utf-8")
    print(f"Muse's comparison: {run_dir / 'muse-compare.md'}\n"
          f"Claude: read both diffs and the comparison, then run `record` with your verdict.")


def first_line_exit(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return len(lines) > 1 and lines[1] == "exit 0"


def record(a):
    run_dir = mr.RUNS / a.run
    cal = json.loads((run_dir / "calibration.json").read_text(encoding="utf-8"))
    row = {"run": a.run, "kind": cal["kind"], "backend": cal.get("backend", "proxy"), "verdict": a.verdict,
           "tests_A_pass": first_line_exit(run_dir / "tests-A.txt"),
           "tests_B_pass": first_line_exit(run_dir / "tests-B.txt") if (run_dir / "tests-B.txt").exists() else None,
           "note": a.note, "date": a.run[:8]}
    with LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    rows = [json.loads(l) for l in LEDGER.read_text(encoding="utf-8").splitlines() if l.strip()]
    kinds = {}
    for r in rows:
        kinds.setdefault((r["kind"], r.get("backend", "proxy")), []).append(r)
    made = {}
    for (kind, backend), rs in kinds.items():
        last = rs[-1]
        passed = sum(bool(r["tests_A_pass"]) for r in rs)
        made[f"{kind} ({backend})"] = (f"| {kind} ({backend}) | **{last['verdict']}** | {len(rs)} | {passed}/{len(rs)} | "
                                       f"{last['date']} | {last['note']} |")
    text = RULES.read_text(encoding="utf-8")
    head, _, tail = text.partition(SEP)
    # Rows scored by hand (plain-text jobs with no calibrate run) aren't in the ledger: keep them in place, and only
    # replace or add the rows the ledger makes (bug found by the Server Queue session, 3 December).
    table = []
    for line in tail.split(MARK, 1)[0].splitlines():
        if line.startswith("|"):
            key = line.strip("|").split("|")[0].strip()
            table.append(made.pop(key) if key in made else line)
    table += list(made.values())
    body = SEP + "\n" + "\n".join(table) + "\n\n" + MARK + tail.split(MARK, 1)[-1]
    RULES.write_text(head + body, encoding="utf-8")
    print(f"Recorded {cal['kind']} ({row['backend']}): {a.verdict}. DELEGATION_RULES.md updated.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start"); s.add_argument("--repo", required=True); s.add_argument("--spec", required=True)
    s.add_argument("--kind", required=True); s.add_argument("--dry-run", action="store_true")
    c = sub.add_parser("compare"); c.add_argument("--run", required=True)
    c.add_argument("--wait", type=int, default=45, help="minutes to wait for Track A")
    r = sub.add_parser("record"); r.add_argument("--run", required=True)
    r.add_argument("--verdict", required=True, choices=["delegate", "review-closely", "keep"])
    r.add_argument("--note", default="")
    a = ap.parse_args()
    {"start": start, "compare": compare, "record": record}[a.cmd](a)
