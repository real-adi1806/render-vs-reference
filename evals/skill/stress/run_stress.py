"""Run stress tasks (and trigger prompts) clean-room with `claude -p`. NO README, NO docs in either arm.

  python3 run_stress.py tasks --jobs 4
  python3 run_stress.py triggers --jobs 3
Sandbox: $PIXEL_TRUTH_STRESS_ROOT/sbx/<name>/ (default: <system temp>/pixel-truth-stress; fresh each run).
Both arms: the task's input files + `pixel-truth` and a python3 with Pillow/numpy on PATH (wrappers to the repo venv).
'with' arm only: .claude/skills/pixel-truth/ (SKILL.md + references/).
"""
import json, os, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SKILL = REPO / "skills" / "pixel-truth"
ROOT = Path(os.environ.get("PIXEL_TRUTH_STRESS_ROOT", Path(tempfile.gettempdir()) / "pixel-truth-stress"))
MODELS = {"sonnet": "claude-sonnet-5-5", "haiku": "claude-haiku-5-5"}
RUNS = HERE / "runs"
TRIG = HERE / "triggers"


def make_bin():
    b = ROOT / "bin"; b.mkdir(parents=True, exist_ok=True)
    for name, tgt in (("pixel-truth", REPO / ".venv/bin/pixel-truth"), ("python3", REPO / ".venv/bin/python"), ("python", REPO / ".venv/bin/python")):
        p = b / name; p.write_text(f'#!/bin/sh\nexec "{tgt}" "$@"\n'); p.chmod(0o755)
    return b


def session(name, files_dir, arm, model, prompt, out):
    if (out / "final.txt").exists():
        return f"skip {name}"
    out.mkdir(parents=True, exist_ok=True)
    sbx = ROOT / "sbx" / name
    if sbx.exists(): shutil.rmtree(sbx)
    if files_dir: shutil.copytree(files_dir, sbx)
    else: sbx.mkdir(parents=True)
    if arm == "with":
        d = sbx / ".claude" / "skills" / "pixel-truth"; d.parent.mkdir(parents=True)
        shutil.copytree(SKILL, d, ignore=shutil.ignore_patterns("dev", ".*"))
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")}
    env["PATH"] = f"{make_bin()}:{env['PATH']}"
    cmd = ["claude", "-p", prompt, "--model", MODELS[model], "--setting-sources", "project", "--strict-mcp-config",
           "--no-session-persistence", "--permission-mode", "bypassPermissions", "--max-budget-usd", "2",
           "--output-format", "stream-json", "--verbose"]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=sbx, env=env, capture_output=True, text=True, timeout=900)
        so, se, rc = r.stdout, r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        so, se, rc = (e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")), "TIMEOUT", -9
    (out / "transcript.jsonl").write_text(so)
    final, cost, err = "", None, False
    for line in so.splitlines():
        try: ev = json.loads(line)
        except Exception: continue
        if ev.get("type") == "result":
            final, cost, err = ev.get("result") or "", ev.get("total_cost_usd"), bool(ev.get("is_error"))
    if (sbx / "answer.json").exists(): shutil.copy(sbx / "answer.json", out / "answer.json")
    meta = {"name": name, "model": MODELS[model], "arm": arm, "seconds": round(time.time() - t0, 1), "returncode": rc,
            "cost_usd": cost, "error": (final or se)[-300:] if (rc != 0 or err) else ""}
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    if final and rc == 0 and not err: (out / "final.txt").write_text(final)
    return f"done {name} rc={rc} {meta['seconds']}s cost={cost} final={'yes' if (out/'final.txt').exists() else 'NO'}"


def tasks_jobs():
    spec = json.loads((HERE / "evals.json").read_text())
    jobs = []
    for t in spec["tasks"]:
        for m in MODELS:
            for arm in ("with", "without"):
                n = f"{t['id']}-{m}-{arm}"
                jobs.append((n, HERE / "fixtures" / t["id"], arm, m, spec["preamble"] + "\n\n" + t["prompt"], RUNS / t["id"] / m / arm / "run1"))
    return jobs


def trigger_jobs():
    spec = json.loads((HERE / "triggers.json").read_text())
    jobs = []
    for t in spec["prompts"]:
        n = f"trig-{t['id']}"
        jobs.append((n, HERE / "fixtures" / t["fixtures"] if t.get("fixtures") else None, "with", "haiku", t["prompt"], TRIG / t["id"]))
    return jobs


if __name__ == "__main__":
    jobs = tasks_jobs() if sys.argv[1] == "tasks" else trigger_jobs()
    nj = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 3
    print(len(jobs), "sessions", flush=True)
    with ThreadPoolExecutor(nj) as ex:
        for m in ex.map(lambda j: session(*j), jobs): print(m, flush=True)
