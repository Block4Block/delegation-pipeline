"""Phase 2: run Muse on one spec in a fresh git worktree, with a self-review loop, then verify independently.

    py -3 delegation/muse_run.py --repo C:/path/to/repo --spec delegation/specs/task.md [--dry-run]

Muse runs as a headless `claude -p` child pointed at the endpoint in endpoint.json, with its own config folder,
no Anthropic credentials in its environment, Bash limited to the spec's test command, and no web tools.
Everything lands in delegation/runs/<id>/: spec.md, muse.json, report.md, diff.patch, tests.txt.
"""
import argparse, datetime, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
from urllib.parse import urlparse
import urllib.request

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
# Never hand these to the Muse child: they are the owner's Anthropic credentials.
STRIP_ENV = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL",
             "ANTHROPIC_MODEL", "CLAUDE_CONFIG_DIR")


def load_endpoint():
    # MUSE_ENDPOINT=local picks endpoint-local.json (Inkling on this PC, BIZ18); default is endpoint.json.
    name = os.environ.get("MUSE_ENDPOINT", "").strip()
    cfg = json.loads((HERE / (f"endpoint-{name}.json" if name else "endpoint.json")).read_text(encoding="utf-8"))
    cfg["endpoint_name"] = name or "proxy"  # local = Qwen4 on Unsloth's llama-server (9 December); inkling = Strata
    host = urlparse(cfg["base_url"]).hostname or ""
    if host not in LOCAL_HOSTS and not cfg.get("allow_remote"):
        sys.exit(f"Refused: {cfg['base_url']} is not local, and endpoint.json has allow_remote false (BIZ14). "
                 "Code sent to a remote proxy leaves this PC.")
    if cfg["endpoint_name"] == "local":
        cfg = use_studio(cfg)
    return cfg


# BIZ23 (9 December, the owner chose a): when Unsloth Studio already serves Qwen4 on 8888, the local backend uses that
# server, so the model is never loaded twice on the 16 GB card. The key is read from Studio's own Claude settings file
# on this PC, at run time only; it is never copied into this repo, a log or a report.
STUDIO = "http://127.0.0.1:8888"
STUDIO_SETTINGS = Path.home() / ".unsloth/studio/auth/agents/claude"


def studio_up():
    # Not yet checked against a running Studio (it was stopped on 9 December): try both health paths.
    for path in ("/api/health", "/health"):
        try:
            with urllib.request.urlopen(STUDIO + path, timeout=3) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
    return False


def use_studio(cfg):
    if not studio_up():
        return cfg
    files = sorted(STUDIO_SETTINGS.glob("settings-*.json"), key=lambda f: f.stat().st_mtime, reverse=True)
    for f in files:
        env = json.loads(f.read_text(encoding="utf-8")).get("env", {})
        if env.get("ANTHROPIC_BASE_URL", "").rstrip("/") == STUDIO and env.get("ANTHROPIC_AUTH_TOKEN"):
            cfg = {k: v for k, v in cfg.items() if k != "start_cmd"}
            cfg.update(base_url=STUDIO, model=env.get("ANTHROPIC_MODEL", cfg["model"]), studio=True,
                       _studio_token=env["ANTHROPIC_AUTH_TOKEN"])
            return cfg
    return cfg


# Read, Glob and Grep could open any file on the PC (tested 2 December: Muse read a file in the owner's Temp folder
# from its worktree). run_muse turns on Claude Code's blockReadsOutsideWorkingDirectories, which holds them to the
# worktree and the read-only folders (tested: Temp, README and a write to a read-only folder all refused). These
# patterns are the second layer, for secret-looking files inside those folders. Everything Muse reads goes to its
# endpoint, so on the proxy it leaves the PC.
DENY_READ = [f"{tool}({pat})" for tool in ("Read", "Glob", "Grep")
             for pat in ("**/.env*", "**/*secret*", "**/*credential*", "**/*.pem", "**/*.key", "**/*.p12",
                         "**/*.pfx", "**/id_rsa*", "**/id_ed25519*", "**/claude-proxy*")]

SECRET_RE = re.compile(r"(^|/)(\.env(\..*)?|.*\.(pem|key|p12|pfx)|credentials.*|secrets?\..*|id_(rsa|ed25519).*)$", re.I)


GPU_PS = r"""$o = @(); foreach ($s in (Get-Counter '\GPU Process Memory(*)\Dedicated Usage').CounterSamples) {
  if ($s.CookedValue -gt 2GB -and $s.InstanceName -match '^pid_(\d+)_') {
    $p = Get-Process -Id ([int]$Matches[1]) -ErrorAction SilentlyContinue
    if ($p -and $p.Name -ne 'dwm') { $o += ('{0} ({1} MiB)' -f $p.Name, [int]($s.CookedValue / 1MB)) } } }
$o -join ', '"""


def gpu_busy():
    """Programs other than LM Studio holding over 2 GB of the card (Unsloth Studio, Strata, a game...). Two models on
    the 16 GB card froze the PC on 3 December."""
    try:
        return subprocess.run(["powershell", "-NoProfile", "-Command", GPU_PS], capture_output=True, text=True,
                              timeout=60).stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


_GPU = None   # the gpulock.Lock prepare_local took


def prepare_local(cfg):
    """For an endpoint with a start_cmd (Qwen4 on Unsloth's llama-server): start it unless it already answers.
    Refuses while another program holds over 2 GB of the card (two models froze the PC on 3 December).
    Returns True when this call started the server, False when it was already up or there is nothing to start.
    Stop it afterwards with stop_local(cfg)."""
    if not cfg.get("start_cmd"):
        return False
    # 10 December: the Shorts runner stopped this run's Qwen4 mid-run (ECONNREFUSED) and TBDub crashed while a
    # Qwen4 held 12 GB. Every GPU job takes voice-lab/gpulock.py's one lock; finish_local gives it back.
    global _GPU
    sys.path.insert(0, r"C:/Block4Block-website/business/marketing/voice-lab")
    import gpulock
    _GPU = gpulock.acquire("muse_run local", wait_s=3600, log=print)
    import urllib.request
    def up():
        try:
            with urllib.request.urlopen(cfg["base_url"].rstrip("/") + "/health", timeout=5) as r:
                return b"ok" in r.read()
        except Exception:  # noqa: BLE001
            return False
    if up():
        return False
    busy = gpu_busy()
    if busy:
        sys.exit(f"Refused: another program holds the graphics card ({busy}). Free it first (3 December freeze).")
    # llama-server's CUDA build needs the CUDA 13 runtime DLLs, which only Unsloth Studio's torch ships; without them
    # it silently runs on the CPU (found 10 December: Qwen4 runs before then were CPU-only).
    env = dict(os.environ)
    cuda = cfg.get("cuda_dll_dir", "C:/Users/Admin/.unsloth/studio/unsloth_studio/Lib/site-packages/torch/lib")
    if Path(cuda).is_dir():
        env["PATH"] = str(Path(cuda)) + os.pathsep + env.get("PATH", "")
    try:
        devs = subprocess.run([cfg["start_cmd"][0], "--list-devices"], env=env, capture_output=True, text=True,
                              timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        devs = "CUDA0"
    if "CUDA0" not in devs:
        sys.exit("Refused: llama-server sees no graphics card (CUDA runtime missing), so it would run on the CPU.")
    subprocess.Popen(cfg["start_cmd"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=(0x00000008 | 0x00000200 | 0x08000000) if sys.platform == "win32" else 0)
    for _ in range(180):
        time.sleep(5)
        if up():
            return True
    sys.exit(f"{cfg['model']} did not start within 15 minutes.")


def finish_local(cfg, started):
    """Stop the server this run started (it held 24 GB after the 9 December run); leave one that was already
    up alone, and keep it when MUSE_KEEP_LOCAL=1."""
    if started and os.environ.get("MUSE_KEEP_LOCAL") != "1":
        stop_local(cfg)
    global _GPU
    if _GPU and not (started and os.environ.get("MUSE_KEEP_LOCAL") == "1"):
        _GPU.release()
        _GPU = None


def stop_local(cfg):
    """Stop the server prepare_local started (matched by its port), giving the card back."""
    port = str(cfg["base_url"].rsplit(":", 1)[-1]).strip("/")
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    f"Get-CimInstance Win32_Process -Filter \"Name='llama-server.exe'\" | Where-Object {{ $_.CommandLine -match '--port {port}' }} | ForEach-Object {{ Stop-Process -Id $_.ProcessId -Force }}"],
                   capture_output=True, timeout=60)


def bat_token(cfg):
    bat = cfg.get("auth_token_from_bat")
    if bat and Path(bat).exists():
        m = re.search(r"ANTHROPIC_AUTH_TOKEN=(\S+)", Path(bat).read_text(encoding="utf-8", errors="replace"))
        return m.group(1) if m else ""
    return ""


def remote_guard(cfg, repo):
    """With a remote endpoint, refuse a repo whose tracked files include secrets (BIZ14)."""
    if (urlparse(cfg["base_url"]).hostname or "") in LOCAL_HOSTS:
        return
    hits = [f for f in git(repo, "ls-files").splitlines() if SECRET_RE.search(f)]
    if hits:
        sys.exit("Refused: the endpoint is remote and this repo tracks secret-looking files: " + ", ".join(hits[:10]))


def section(spec_text, name):
    m = re.search(rf"^## {re.escape(name)}\s*\n(.*?)(?=^## |\Z)", spec_text, re.S | re.M)
    return m.group(1).strip() if m else ""


def test_command(spec_text):
    body = section(spec_text, "Test command")
    m = re.search(r"```[^\n]*\n(.*?)```", body, re.S)
    cmd = (m.group(1) if m else body).strip()
    if not cmd or "\n" in cmd:
        sys.exit("The spec needs exactly one line under '## Test command'.")
    return cmd


def files_in_scope(spec_text):
    return [re.sub(r"\s*\(.*\)$", "", ln.lstrip("- ").strip()).replace("\\", "/")
            for ln in section(spec_text, "Files in scope").splitlines() if ln.strip().startswith("-")]


def git(repo, *args, check=True):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=check,
                          encoding="utf-8", errors="replace").stdout.strip()


def new_run_id(spec_path):
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    return f"{stamp}-{re.sub(r'[^a-z0-9]+', '-', Path(spec_path).stem.lower()).strip('-')}"


def add_worktree(repo, path, branch, base):
    git(repo, "worktree", "add", "-b", branch, str(path), base)


ENV_KEEP = {"SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PATH", "PATHEXT", "TEMP", "TMP", "USERPROFILE",
            "HOMEDRIVE", "HOMEPATH", "HOME", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "PROGRAMFILES",
            "PROGRAMFILES(X86)", "PROGRAMW6432", "COMMONPROGRAMFILES", "COMMONPROGRAMFILES(X86)", "COMMONPROGRAMW6432",
            "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "OS", "LANG", "LC_ALL", "PYTHONUTF8", "PYTHONIOENCODING",
            "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "SSL_CERT_FILE", "NODE_EXTRA_CA_CERTS", "CLAUDE_CODE_GIT_BASH_PATH"}


# Only what a Windows program needs (9 December): copying the whole environment handed Muse the owner's email
# (CLAUDE_CODE_USER_EMAIL), org id, a GitHub token and the desktop app's messaging token, and Claude Code put the email
# into every Muse session's context, so it reached the proxy.
def muse_env(cfg):
    env = {k: v for k, v in os.environ.items() if k.upper() in ENV_KEEP}
    token = os.environ.get(cfg.get("auth_token_env", ""), "") or cfg.get("_studio_token") or bat_token(cfg) or "local"
    env.update({"ANTHROPIC_BASE_URL": cfg["base_url"], "ANTHROPIC_AUTH_TOKEN": token, "ANTHROPIC_MODEL": cfg["model"],
                "CLAUDE_CONFIG_DIR": str(HERE / ".muse-config"), "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
                "DISABLE_AUTOUPDATER": "1", "PYTHONDONTWRITEBYTECODE": "1", "DISABLE_TELEMETRY": "1", "DISABLE_ERROR_REPORTING": "1"})
    return env


USAGE = RUNS / "usage.jsonl"


def log_usage(**row):
    """One line per Muse call, so we learn which backend is worth it for which job (BIZ18)."""
    RUNS.mkdir(parents=True, exist_ok=True)
    row = {"at": datetime.datetime.now().isoformat(timespec="seconds"), **row}
    with USAGE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")


def ask(prompt, max_tokens=16000, timeout=600, cfg=None, job="", effort=None):
    """One plain question to the endpoint (no tools, no files). Returns only the text blocks of the reply, because
    Inkling sends a thinking block first. Sends no key when there is none (the local endpoint needs none).
    effort ("low", "medium", "high") sends output_config.effort: at the default, Muse can spend the whole budget
    thinking and return no text (Lectern's playtests, 3 December); "low" answered in 9 s. Turning thinking off is
    refused by the proxy (400)."""
    import urllib.request
    cfg = cfg or load_endpoint()
    started = prepare_local(cfg)
    try:
        return _ask(prompt, max_tokens, timeout, cfg, job, effort)
    finally:
        finish_local(cfg, started)   # 10 December: a left-over Qwen4 held 15 GB and blocked TBDub


def _ask(prompt, max_tokens, timeout, cfg, job, effort):
    token = os.environ.get(cfg.get("auth_token_env", ""), "") or cfg.get("_studio_token") or bat_token(cfg)
    headers = {"Content-Type": "application/json", "anthropic-version": "2023-06-01"}
    if token:
        headers.update({"x-api-key": token, "Authorization": f"Bearer {token}"})
    body = {"model": cfg["model"], "max_tokens": max_tokens, "messages": [{"role": "user", "content": prompt}]}
    if effort:
        body["output_config"] = {"effort": effort}
    req = urllib.request.Request(cfg["base_url"].rstrip("/") + "/v1/messages", json.dumps(body).encode(), headers)
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read())
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    u = data.get("usage", {})
    # Anthropic-style usage splits the prompt into uncached, cache-written and cache-read parts (Strata reports
    # input_tokens 1 and the rest as cache_creation), so the prompt size is their sum.
    prompt_tokens = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    log_usage(kind="ask", job=job, backend=cfg["endpoint_name"], model=cfg["model"], seconds=round(time.time() - t0, 1),
              input_tokens=prompt_tokens, cached_tokens=u.get("cache_read_input_tokens"),
              output_tokens=u.get("output_tokens"), empty=not text.strip(), **({"effort": effort} if effort else {}))
    return text


def rule_path(p):
    """C:\\x\\y -> //c/x/y, the form Claude Code's permission rules use for an absolute Windows path."""
    p = str(Path(p).resolve()).replace("\\", "/")
    return "//" + p[0].lower() + p[2:] if re.match(r"^[A-Za-z]:/", p) else p


def read_dirs(spec_text, test_cmd):
    """Folders outside the worktree Muse may read but not edit: the folders of any absolute path in the test command
    (a job's checker and its input data), plus any listed under '## Read-only folders' in the spec."""
    dirs = {str(Path(m).parent) for m in re.findall(r"[A-Za-z]:[\\/][^\s\"']+", test_cmd) if Path(m).exists()}
    dirs |= {ln.lstrip("- ").strip() for ln in section(spec_text, "Read-only folders").splitlines() if ln.strip().startswith("-")}
    return sorted(d for d in dirs if Path(d).is_dir())


# A short system prompt, six tools, no skills, MCP or project settings (so no CLAUDE.md): Claude Code's own preset
# took about 16k tokens, half of Inkling's 32k window, before Muse read a file (3 December). Now about 5k.
SYSTEM = ("You are Muse, a coding agent working alone in a git worktree on Windows; there is no user to ask. "
          "Look with Read, Glob and Grep; change files with Edit and Write; use Bash only for the commands you are "
          "allowed. Keep your messages short and follow the task's rules exactly.")


def run_muse(cfg, cwd, prompt, allowed, out_json, dry_run=False, resume=None, ro_dirs=()):
    # One --disallowedTools and one --add-dir: a repeated flag could replace the earlier list instead of adding to it.
    deny = ["WebFetch", "WebSearch", "Agent", *DENY_READ]
    for d in ro_dirs:   # readable, never editable
        deny += [f"Edit({rule_path(d)}/**)", f"Write({rule_path(d)}/**)"]
    lean = ["--system-prompt", SYSTEM, "--tools", "Read,Edit,Write,Glob,Grep,Bash", "--disable-slash-commands",
            "--strict-mcp-config"]
    cmd = ["claude", "-p", prompt, "--model", cfg["model"], "--output-format", "json", *lean,
           "--permission-mode", "acceptEdits", "--setting-sources", "user",
           # Claude Code's own block on file-tool reads outside the working folders; DENY_READ is a second layer.
           "--settings", json.dumps({"permissions": {"blockReadsOutsideWorkingDirectories": True}}),
           "--allowedTools", *allowed, "--disallowedTools", *deny]
    if ro_dirs:
        cmd += ["--add-dir", *ro_dirs]
    if resume:
        cmd += ["--resume", resume]
    if dry_run:
        print("DRY RUN, would run in", cwd, ":\n ", " ".join(c if " " not in c else repr(c) for c in cmd[:2]),
              "<prompt>", " ".join(cmd[3:]))
        return {}
    (HERE / ".muse-config").mkdir(exist_ok=True)
    claude = shutil.which("claude") or "claude"
    try:
        p = subprocess.run([claude, *cmd[1:]], cwd=cwd, env=muse_env(cfg), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=cfg["timeout_minutes"] * 60,
                           creationflags=0x08000000 if sys.platform == "win32" else 0)
        out = p.stdout
    except subprocess.TimeoutExpired as e:
        out = json.dumps({"is_error": True, "result": f"timed out after {cfg['timeout_minutes']} min",
                          "partial": (e.stdout or "")[-4000:] if isinstance(e.stdout, str) else ""})
    Path(out_json).write_text(out, encoding="utf-8")
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return {"is_error": True, "result": out[-4000:]}


def implement_prompt(spec_text, test_cmd, max_rounds):
    return f"""You are implementing one small task in this git worktree. The spec is below.

Rules:
- Change only the files listed under "Files in scope". Do not commit, push, or touch anything outside this folder.
- Match the completeness of the reference example: no stubs, no TODOs, no placeholder logic.
- Mandatory loop, up to {max_rounds} rounds: implement; run `{test_cmd}`; run `git diff` and check every acceptance
  criterion against it; fix what fails. Stop only when the tests pass and every criterion is met, or rounds run out.
- Final message: for each acceptance criterion, MET or NOT MET with one line of evidence; then the last test output
  summary; then anything you were unsure about.

{spec_text}"""


def verify(repo, base, wt, test_cmd, scope, run_dir, suffix=""):
    t = subprocess.run(test_cmd, cwd=wt, shell=True, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=900, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    # Test runs leave caches (Python's __pycache__) that aren't Muse's changes: drop them before the scope check.
    for junk in Path(wt).rglob("__pycache__"):
        if ".git" not in junk.parts:
            shutil.rmtree(junk, ignore_errors=True)
    (run_dir / f"tests{suffix}.txt").write_text(f"$ {test_cmd}\nexit {t.returncode}\n\n{t.stdout}\n{t.stderr}", encoding="utf-8")
    git(wt, "add", "-A", "-N")
    (run_dir / f"diff{suffix}.patch").write_text(git(wt, "diff", base), encoding="utf-8")
    changed = [f for f in git(wt, "diff", "--name-only", base).splitlines() if f]
    removed = [f for f in git(wt, "diff", "--name-only", "--diff-filter=D", base).splitlines() if f]
    outside = [f for f in changed if scope and f not in scope]
    return {"tests_exit": t.returncode, "changed": changed, "removed": removed, "outside_scope": outside}


def problems(result, checks):
    """What the harness itself finds wrong after a Muse turn. Empty means: review at normal effort."""
    out = []
    if checks["tests_exit"] != 0:
        out.append(f"the test command fails (exit {checks['tests_exit']})")
    if checks["outside_scope"]:
        out.append("files outside the spec's scope changed: " + ", ".join(checks["outside_scope"]))
    if checks["removed"]:
        out.append("files deleted: " + ", ".join(checks["removed"]))
    if not checks["changed"]:
        out.append("nothing changed")
    if result.get("is_error"):
        out.append("Muse's run ended in an error: " + str(result.get("result", ""))[:300])
    if re.search(r"\bNOT MET\b", str(result.get("result", ""))):
        out.append("Muse marked an acceptance criterion NOT MET")
    return out


def write_report(run_dir, meta, result, checks, suffix="", rounds=1, cfg=None):
    found = problems(result, checks)
    gate = ("DEEP REVIEW: " + "; ".join(found)) if found else "NORMAL REVIEW: tests pass, scope kept, every criterion MET"
    lines = [f"# Muse run {run_dir.name}", "",
             f"- **Gate: {gate}**",
             f"- Backend: {(cfg or {}).get('endpoint_name', '?')} ({(cfg or {}).get('model', '?')}); rounds: {rounds}",
             f"- Tests (run again by the script, not Muse): {'PASS' if checks['tests_exit'] == 0 else 'FAIL'} (exit {checks['tests_exit']})",
             f"- Files changed: {', '.join(checks['changed']) or 'none'}",
             f"- Files deleted: {', '.join(checks['removed']) or 'none'}",
             f"- Outside the spec's scope: {', '.join(checks['outside_scope']) or 'none'}",
             f"- Muse turns (last round): {result.get('num_turns', '?')}, error: {result.get('is_error', '?')}",
             f"- Worktree: {meta['worktree']} (branch {meta['branch']}, base {meta['base'][:10]})", "",
             "## Gate", "Start at normal effort. Go deeper only when the gate line above says DEEP REVIEW or the diff looks "
             "like a stub. List every removal in your report (rule 8).",
             "", "## Muse's final message", "", str(result.get("result", "(none)"))]
    (run_dir / f"report{suffix}.md").write_text("\n".join(lines), encoding="utf-8")
    return found


def fatal(result):
    """Errors another round can't fix: the context is full, or the endpoint refused the request (4xx). The 3 December
    Inkling run retried prompt_too_long three times, 10 minutes each."""
    return result.get("terminal_reason") == "prompt_too_long" or str(result.get("api_error_status") or "").startswith("4")


def fix_prompt(found, test_cmd):
    return ("The harness re-ran its own checks after your last turn and found:\n- " + "\n- ".join(found) +
            f"\n\nFix these within the files in scope, run `{test_cmd}` again, check the diff against every acceptance "
            "criterion, and give your final message again in the same format. If a criterion cannot be met, say why.")


def resolve_spec(given):
    """The spec file, found the same way from any folder: as given, then under delegation/ or delegation/specs/,
    with or without .md. (10 December: three Qwen4 runs never started over a relative path from the wrong folder.)"""
    here = Path(__file__).resolve().parent
    g = Path(given)
    names = [g] + ([g.with_suffix(".md")] if g.suffix != ".md" else [])
    for n in names:
        for c in (n, here.parent / n, here / n, here / "specs" / n, here / "specs" / n.name):
            if c.is_file():
                return c.resolve()
    sys.exit(f"Spec not found: {given} (looked from {Path.cwd()} and in {here / 'specs'})")


def pair_commands(repo, spec, base):
    """The two runs of one calibration pair, Muse Spark (proxy) then Qwen4 (local), every path absolute."""
    argv = [sys.executable, str(Path(__file__).resolve()), "--repo", str(Path(repo).resolve()),
            "--spec", str(resolve_spec(spec)), "--base", base]
    proxy = {k: v for k, v in os.environ.items() if k != "MUSE_ENDPOINT"}
    return [(argv, proxy), (argv, {**proxy, "MUSE_ENDPOINT": "local"})]


def run_pair(repo, spec, base):
    """Both backends at once; each one's last line (its report path, or why it stopped) is printed."""
    procs = [subprocess.Popen(a, env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                              errors="replace") for a, e in pair_commands(repo, spec, base)]
    code = 0
    for name, pr in zip(("Muse Spark", "Qwen4"), procs):
        out = pr.communicate()[0].strip().splitlines()
        print(f"{name}: {out[-1] if out else '(no output)'} (exit {pr.returncode})")
        code = code or pr.returncode
    return code


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--base", default="HEAD")
    ap.add_argument("--run-id")
    ap.add_argument("--track", default="", help="used by calibrate.py: A")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--pair", action="store_true", help="run on Muse Spark and Qwen4 at once (calibration pairs)")
    a = ap.parse_args(argv)
    if a.pair:
        sys.exit(run_pair(a.repo, a.spec, a.base))
    a.spec = str(resolve_spec(a.spec))

    cfg = load_endpoint()
    repo = Path(a.repo).resolve()
    remote_guard(cfg, repo)
    spec_text = Path(a.spec).read_text(encoding="utf-8")
    test_cmd, scope = test_command(spec_text), files_in_scope(spec_text)
    if not scope:
        sys.exit("The spec lists no files under '## Files in scope', so the scope check could not catch anything.")
    run_id = a.run_id or new_run_id(a.spec)
    run_dir = RUNS / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "spec.md").write_text(spec_text, encoding="utf-8")
    base = git(repo, "rev-parse", a.base)
    suffix = f"-{a.track}" if a.track else ""
    wt, branch = run_dir / f"wt{suffix or '-muse'}", f"muse/{run_id}{suffix}"
    ro = read_dirs(spec_text, test_cmd)
    meta = {"repo": str(repo), "base": base, "worktree": str(wt), "branch": branch, "test_cmd": test_cmd,
            "scope": scope, "read_only_dirs": ro}
    (run_dir / f"meta{suffix}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    allowed = ["Read", "Edit", "Write", "Glob", "Grep", f"Bash({test_cmd})", "Bash(git diff:*)", "Bash(git status:*)"]
    if a.dry_run:
        run_muse(cfg, wt, "", allowed, None, dry_run=True, ro_dirs=ro)
        print("Test command:", test_cmd, "| scope:", scope, "| read-only folders:", ro)
        return run_dir
    started = prepare_local(cfg)
    try:
        add_worktree(repo, wt, branch, base)
        t0 = time.time()
        result = run_muse(cfg, wt, implement_prompt(spec_text, test_cmd, cfg["max_rounds"]), allowed,
                          run_dir / f"muse{suffix}.json", ro_dirs=ro)
        checks = verify(repo, base, wt, test_cmd, scope, run_dir, suffix)
        rounds = 1
        # The owner's Phase 2: Muse iterates until the checks pass before control returns. Muse's own loop is asked for
        # in the prompt; this outer loop enforces it with the harness's checks, in the same Muse session.
        while ((found := problems(result, checks)) and rounds < cfg["max_rounds"] and result.get("session_id")
               and not fatal(result)):
            rounds += 1
            result = run_muse(cfg, wt, fix_prompt(found, test_cmd), allowed, run_dir / f"muse{suffix}-r{rounds}.json",
                              resume=result["session_id"], ro_dirs=ro)
            checks = verify(repo, base, wt, test_cmd, scope, run_dir, suffix)
        found = write_report(run_dir, meta, result, checks, suffix, rounds, cfg)
        # The run's tokens: the last round's modelUsage, which adds up every round of the resumed session. "usage" holds
        # only the last request (270 vs 14,382 output tokens in the 3 December Inkling run).
        last = run_dir / (f"muse{suffix}.json" if rounds == 1 else f"muse{suffix}-r{rounds}.json")
        try:
            mu = json.loads(last.read_text(encoding="utf-8")).get("modelUsage") or {}
        except (OSError, ValueError):
            mu = {}
        u = {"input_tokens": sum(v.get("inputTokens") or 0 for v in mu.values()),
             "cache_creation_input_tokens": sum(v.get("cacheCreationInputTokens") or 0 for v in mu.values()),
             "cache_read_input_tokens": sum(v.get("cacheReadInputTokens") or 0 for v in mu.values()),
             "output_tokens": sum(v.get("outputTokens") or 0 for v in mu.values())}
        log_usage(kind="run", run=run_id, track=a.track, backend=cfg["endpoint_name"], model=cfg["model"],
                  rounds=rounds, seconds=round(time.time() - t0, 1), tests_pass=checks["tests_exit"] == 0,
                  deep_review=bool(found),
                  input_tokens=sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
                  cached_tokens=u.get("cache_read_input_tokens") or 0, output_tokens=u.get("output_tokens") or 0)
        print(f"Done: {run_dir / f'report{suffix}.md'}")
        return run_dir
    finally:
        finish_local(cfg, started)


if __name__ == "__main__":
    main()
