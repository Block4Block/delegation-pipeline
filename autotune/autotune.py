"""Autotune: find the fastest Ollama settings for one model on this PC, without losing quality.

Inspired by tobi/dgx-station-autoresearch (owner, 2 December 2026): hypothesis, one change, bounded
benchmark, keep or revert, every cycle logged. That repo needs a GB300; this one tunes what Ollama lets
us change per request on this PC (RTX 4070 Ti SUPER 16 GB, i7-14790F, 32 GB RAM).

Usage:
  py -3 delegation\\autotune\\autotune.py --model qwen3.8:27b --cycles 8 [--proposer muse|local]

The proposer only ever sees settings and numbers (never files), so Muse via the consultedo proxy is safe.
If Muse fails or proposes something out of range, the local hill-climb proposes instead.
"""
import argparse, json, random, re, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLLAMA = "http://localhost:11434"
CYCLE_CAP_S = 300  # every benchmark is capped, as in the reference repo

# What one change may touch, and the allowed values. Per-request Ollama options only (no restart).
SPACE = {
    "num_gpu":    ["auto", 0, 8, 16, 24, 32, 40, 48, 56, 64, 72, 80, 99],
    "num_ctx":    [2048, 4096, 8192, 16384],
    "num_batch":  [128, 256, 512, 1024, 2048],
    "num_thread": [4, 6, 8, 12, 16, 24],
    "use_mmap":   [True, False],
}
# "auto" lets Ollama split the model itself: forcing 99 layers onto the card made qwen3.8:27b 2x slower (2 Dec).
START = {"num_gpu": "auto", "num_ctx": 4096, "num_batch": 512, "num_thread": 8, "use_mmap": True}

# Quality guard: fixed prompts with checkable answers. A setting that changes any answer is rejected.
CHECKS = [
    ("What is 17 * 23? Answer with the number only.", r"\b391\b"),
    ("A Block4Block claim is 3 by 3 chunks. How many blocks wide is it, if a chunk is 16 blocks? Number only.", r"\b48\b"),
    ("Spell 'lectern' backwards, lowercase, nothing else.", r"nretcel"),
]
SPEED_PROMPT = "Write a 200-word description of a Minecraft server where breaking a block costs one of that block."


def post(path, body, timeout):
    req = urllib.request.Request(OLLAMA + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def gen(model, prompt, opts, n, deadline):
    left = deadline - time.time()
    if left <= 5:
        raise TimeoutError("cycle cap reached")
    opts = {k: v for k, v in opts.items() if v != "auto"}
    return post("/api/generate", {"model": model, "prompt": prompt, "stream": False, "think": False,
                                  "options": {**opts, "num_predict": n, "temperature": 0, "seed": 1}}, left)


def bench(model, opts):
    deadline = time.time() + CYCLE_CAP_S
    t0 = time.time()
    try:
        post("/api/generate", {"model": model, "keep_alive": 0}, 60)  # unload so load-time settings apply
        warm = gen(model, "Hi", opts, 1, deadline)
        gen(model, SPEED_PROMPT, opts, 64, deadline)  # warm the GPU so the first cycle is not cold
        load_s = warm.get("load_duration", 0) / 1e9
        r = gen(model, SPEED_PROMPT, opts, 256, deadline)
        decode = r["eval_count"] / max(r["eval_duration"] / 1e9, 1e-9)
        prefill = r.get("prompt_eval_count", 0) / max(r.get("prompt_eval_duration", 1) / 1e9, 1e-9)
        fails = [p for p, rx in CHECKS if not re.search(rx, gen(model, p, opts, 32, deadline)["response"].lower())]
        return {"ok": True, "decode_tps": round(decode, 2), "prefill_tps": round(prefill, 1),
                "load_s": round(load_s, 1), "quality_fails": fails, "wall_s": round(time.time() - t0, 1)}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"[:300], "wall_s": round(time.time() - t0, 1)}


def score(res, base_fails):
    if not res.get("ok") or len(res["quality_fails"]) > base_fails:
        return -1.0
    return res["decode_tps"]  # decode speed is what a coding agent waits on


def local_propose(best, tried):
    for _ in range(200):
        k = random.choice(list(SPACE))
        vals = SPACE[k]
        i = vals.index(best[k]) if best[k] in vals else 0
        j = min(max(i + random.choice([-2, -1, 1, 2]), 0), len(vals) - 1) if k != "use_mmap" else 1 - i
        cand = {**best, k: vals[j]}
        if json.dumps(cand, sort_keys=True) not in tried:
            return cand, f"local: try {k}={vals[j]}"
    return None, "local: space exhausted"


def muse_propose(best, history, tried):
    sys.path.insert(0, str(HERE.parent))
    import muse_run
    prompt = ("You tune Ollama on an RTX 4070 Ti SUPER 16 GB, i7-14790F (8P+16E cores), 32 GB RAM. Maximise decode "
              "tokens/s without new quality failures. Change exactly ONE setting from the best config. Allowed values: "
              f"{json.dumps(SPACE)}\nBest: {json.dumps(best)}\nHistory (newest last): {json.dumps(history[-12:])}\n"
              'Reply with JSON only: {"setting": ..., "value": ..., "why": "one sentence"}')
    text = muse_run.ask(prompt, max_tokens=4000, timeout=180, job="autotune")
    p = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
    k, v = p["setting"], p["value"]
    if k not in SPACE or v not in SPACE[k]:
        raise ValueError(f"out of range: {k}={v}")
    cand = {**best, k: v}
    if json.dumps(cand, sort_keys=True) in tried:
        raise ValueError("already tried")
    return cand, "muse: " + str(p.get("why", ""))[:200]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--cycles", type=int, default=8)
    ap.add_argument("--proposer", choices=["muse", "local"], default="local")
    a = ap.parse_args(argv)

    out = HERE / "results" / re.sub(r"[^\w.-]", "_", a.model)
    out.mkdir(parents=True, exist_ok=True)
    best_file = out / "best.json"
    best = json.loads(best_file.read_text())["options"] if best_file.exists() else dict(START)
    history, tried = [], set()

    base = bench(a.model, best)
    if not base.get("ok"):
        sys.exit(f"Baseline failed: {base}")
    base_fails = len(base["quality_fails"])
    best_score = score(base, base_fails)
    print(f"baseline {best}: {base}")

    for c in range(1, a.cycles + 1):
        tried.add(json.dumps(best, sort_keys=True))
        try:
            cand, why = muse_propose(best, history, tried) if a.proposer == "muse" else local_propose(best, tried)
        except Exception as e:
            cand, why = local_propose(best, tried)
            why += f" (muse failed: {type(e).__name__})"
        if cand is None:
            break
        tried.add(json.dumps(cand, sort_keys=True))
        res = bench(a.model, cand)
        s = score(res, base_fails)
        kept = s > best_score * 1.02  # keep only a real (>2%) gain, else revert
        change = {k: v for k, v in cand.items() if best.get(k) != v}
        rec = {"cycle": c, "at": datetime.now().isoformat(timespec="seconds"), "change": change, "why": why,
               "result": res, "kept": kept}
        (out / f"cycle-{datetime.now():%Y%m%dT%H%M%S}-{c}.json").write_text(json.dumps(rec, indent=1))
        history.append({"change": change, "decode_tps": res.get("decode_tps"), "ok": res.get("ok"),
                        "quality_fails": len(res.get("quality_fails", [])), "kept": kept})
        print(f"cycle {c} {change} -> {res.get('decode_tps', res.get('error'))} {'KEEP' if kept else 'revert'} ({why})")
        if kept:
            best, best_score = cand, s
            best_file.write_text(json.dumps({"model": a.model, "options": best, "decode_tps": s,
                                             "at": rec["at"]}, indent=1))

    lines = [f"# Autotune: {a.model}", "", f"Best options: `{json.dumps(best)}`",
             f"Decode: {best_score} tok/s (baseline {base['decode_tps']})", "", "| cycle | change | tok/s | kept |",
             "|---|---|---|---|"]
    lines += [f"| {i+1} | `{json.dumps(h['change'])}` | {h['decode_tps']} | {'yes' if h['kept'] else 'no'} |"
              for i, h in enumerate(history)]
    (out / "latest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
