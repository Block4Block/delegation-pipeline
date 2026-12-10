"""Claude token use in Block4Block sessions, read from Claude Code's own transcripts.

Every assistant reply in ~/.claude/projects/C--Block4Block-website*/ (subagents included) carries the API's usage
counts. A reply is counted once (by requestId). It is put in a bucket by the tool calls it makes:
  dashboard   - touches the delegation activity page (dashboard_feed.py, delegation/dashboard, its artifact)
  delegation  - touches the rest of the delegation system (delegation/, muse_run, calibrate, muse-jobs, the skill)
  other       - everything else
This is an estimate: thinking and replies with no tool call between delegation steps count as "other".
Run on its own it prints totals; dashboard_feed.py imports rows().
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path.home() / ".claude" / "projects"
DASHBOARD = ("dashboard_feed", "delegation/dashboard", "delegation\\\\dashboard", "delegation\\dashboard",
             "df1af694-708d-4a1b-afdc-ed0d20bb7f46", "UYuBxF8NrcoMjqWAvyNsW5", "dashboard-feed.json")
DELEGATION = ("delegation/", "delegation\\", "muse_run", "calibrate.py", "delegate-to-muse", "muse-jobs", "muse_jobs",
              "DELEGATION_RULES", "replay_local", "MUSE_ENDPOINT", "wt-muse-jobs", "claude_tokens")


def bucket(content):
    text = " ".join(json.dumps(b.get("input", {})) + " " + str(b.get("name", ""))
                    for b in content if isinstance(b, dict) and b.get("type") == "tool_use")
    if not text:
        return "other"
    if any(m in text for m in DASHBOARD):
        return "dashboard"
    if any(m in text for m in DELEGATION):
        return "delegation"
    return "other"


def rows():
    seen, out = set(), defaultdict(lambda: defaultdict(int))
    for d in ROOT.glob("C--Block4Block-website*"):
        for f in d.rglob("*.jsonl"):
            with open(f, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if '"usage"' not in line:
                        continue
                    try:
                        e = json.loads(line)
                    except ValueError:
                        continue
                    m = e.get("message") or {}
                    u = m.get("usage")
                    if e.get("type") != "assistant" or not u:
                        continue
                    key = e.get("requestId") or m.get("id") or e.get("uuid")
                    content = m.get("content") or []
                    b = bucket(content)
                    rid = (key, b)
                    if key in seen:
                        # later lines of the same reply carry more content blocks; move it to a delegation bucket
                        # if one of them is a delegation call
                        prev = seen_bucket.get(key)
                        if b != "other" and prev == "other":
                            day = seen_day[key]
                            for k, v in seen_usage[key].items():
                                out[(day, prev)][k] -= v
                                out[(day, b)][k] += v
                            seen_bucket[key] = b
                        continue
                    seen.add(key)
                    day = (e.get("timestamp") or "")[:10]
                    use = {"fresh_in": (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0),
                           "cache_read": u.get("cache_read_input_tokens") or 0,
                           "output": u.get("output_tokens") or 0, "replies": 1}
                    seen_bucket[key], seen_day[key], seen_usage[key] = b, day, use
                    for k, v in use.items():
                        out[(day, b)][k] += v
    return [{"day": day, "bucket": b, **vals} for (day, b), vals in sorted(out.items()) if day]


seen_bucket, seen_day, seen_usage = {}, {}, {}

if __name__ == "__main__":
    tot = defaultdict(lambda: defaultdict(int))
    for r in rows():
        for k in ("fresh_in", "cache_read", "output", "replies"):
            tot[r["bucket"]][k] += r[k]
            tot["all"][k] += r[k]
    for b in ("all", "delegation", "dashboard", "other"):
        t = tot[b]
        print(f"{b:11} replies {t['replies']:>8,}  new input {t['fresh_in']:>14,}  cache reads {t['cache_read']:>16,}"
              f"  output {t['output']:>12,}", file=sys.stdout)
