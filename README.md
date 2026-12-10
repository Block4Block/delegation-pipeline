# Muse delegation (Claude plans and reviews, Muse implements)

The owner asked for this on 2 December 2026 (Business queue, Anything else): Claude is architect, orchestrator and
final reviewer; Muse Spark (`muse-spark-1.3-contributor`) does the heavy implementation, to stretch the Claude Pro
budget without losing quality. Three parts: calibration (Phase 1), the production loop (Phase 2) and a cache-aware gate.
BIZ18 (2 December) added a second backend: Inkling 2 Mini on this PC, run side by side to learn which fits each job.

## Wiring (why it is built this way)

- **Muse runs as its own headless `claude -p` process**, never inside an interactive Claude session. The endpoint
  variables are set only in that child, the owner's Anthropic credentials are stripped from its environment, and it
  gets its own config folder (`delegation/.muse-config`), so its history never mixes with the owner's sessions.
- **Two backends.** `endpoint.json` is the consultedo proxy (BIZ14: the owner chose it; the token is read from
  `claude-proxy.bat`, never copied). `endpoint-local.json` is Inkling 2 Mini through Strata on this PC
  (`http://127.0.0.1:8080`), picked with `MUSE_ENDPOINT=local`. On the proxy, everything Muse reads leaves the PC.
- **Muse works in a throwaway git worktree** on its own branch (`muse/<task>`), never in a checkout a session uses.
- **What Muse can reach** (each tested on 2 December with a canary file):
  - File tools (Read, Glob, Grep, Edit, Write) are held to the worktree by Claude Code's
    `blockReadsOutsideWorkingDirectories`, plus read-only folders: the folders of any absolute path in the spec's
    test command, and any listed under `## Read-only folders`. Writes there are denied.
  - Secret-looking files (`.env`, `*secret*`, keys, `claude-proxy*`) are denied even inside those folders, and on the
    proxy `muse_run.py` refuses a repo that tracks any.
  - Bash: the test command, `git diff`, `git status`, and the read-only and in-folder commands Claude Code allows by
    itself (it refused a `cat` outside the worktree). Not a hard sandbox: Claude Code's Bash sandbox doesn't run on
    native Windows, and the test command runs code Muse may have written. The gate reads the diff for that reason.
  - No WebFetch, WebSearch or subagents.
- **Nothing merges without Claude's gate** (rule 8 in the root CLAUDE.md): the diff is checked against what is live,
  and every removal is listed.

## Files

| File | What it is |
|---|---|
| `endpoint.json`, `endpoint-local.json`, `endpoint-inkling.json` | The backends: the proxy, Qwen4 on Unsloth's llama-server (local, since 9 December) and Inkling in Strata. |
| `spec-template.md` | Copy for each task: goal, files in scope, acceptance criteria, test command, reference example. |
| `muse_run.py` | Phase 2 runner, plus `ask()` for one plain question (no tools) that any job can reuse. |
| `calibrate.py` | Phase 1: Track A (Muse) in the background while Claude does Track B, then Muse's self-comparison. |
| `DELEGATION_RULES.md` | The routing guide: verdict per task kind and backend, and the per-job backend scores (BIZ18). |
| `daily-jobs.ps1` | The four daily report jobs (BIZ16/17), on both backends (BIZ18). Task Scheduler: "Block4Block Muse jobs". |
| `runs/` | One folder per run (spec, Muse's log, report, diff, tests), `usage.jsonl` (every Muse call), `ledger.jsonl` (verdicts), `dual/` (daily pairs). |
| `autotune/` | Speed tuning for Ollama models on this PC. Strata models tune themselves (`strata launch --tune`). |

## Phase 1: calibration (a new kind of task)

```powershell
py -3 delegation\calibrate.py start --repo C:\path\to\repo --spec delegation\specs\my-task.md --kind "pure function + tests"
```

Track A (Muse) starts in the background. Claude does Track B in the printed worktree at the same time, without opening
Track A. Then:

```powershell
py -3 delegation\calibrate.py compare --run <id>
```

It waits for Track A, then Muse compares its diff with Claude's and reports where it fell short. Claude scores it:

```powershell
py -3 delegation\calibrate.py record --run <id> --verdict delegate|review-closely|keep --note "why"
```

Set `MUSE_ENDPOINT=local` before `start` to calibrate the local backend; the verdict is kept per backend.

## Phase 2: production loop (kinds marked delegate)

1. Claude writes the spec from `spec-template.md`: small, one acceptance list, a one-line test command, a reference
   example from the repo's own code.
2. `py -3 delegation\muse_run.py --repo <repo> --spec <spec>`: Muse implements, runs the test command and checks its
   diff against every criterion. Then the script runs its own checks (tests again, scope, deletions, any NOT MET). If
   any fail, it sends them back to the same Muse session, up to `max_rounds`.
3. Claude's gate: `runs/<id>/report.md` opens with a gate line. **NORMAL REVIEW** means tests pass, scope is kept and
   every criterion is MET: review the diff at normal effort. **DEEP REVIEW** names what failed: go deeper. Review
   within the hour, while the prompt cache is warm. Merge or reject, and note it in `DELEGATION_RULES.md`.

## Dashboard (owner's request, 3 December 2026)

"Block4Block delegation activity", https://claude.ai/artifact/UYuBxF8NrcoMjqWAvyNsW5, shows calls, tokens handled outside
Claude, the proxy vs local split, coding runs, backend scores, daily job passes and the scheduler's state.
`dashboard_feed.py` builds `runs/dashboard-feed.json` from the files above (it sends nothing); the desktop app's
scheduled task "Refresh the Muse delegation dashboard" (11:15 daily, after the 10:00 jobs) runs it and uploads the file.
`dashboard/index.html` is the page as stored in the dashboard; edit it there through a Claude session.
