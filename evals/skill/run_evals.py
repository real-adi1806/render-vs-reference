"""Run every eval task clean-room with `claude -p`, with and without the skill.

Clean room = fresh temp folder, no CLAUDE.md, no user settings or skills (--setting-sources
project), no MCP servers. The only difference between arms is that the "with" arm has the skill
folder (SKILL.md and references/) copied to .claude/skills/pixel-truth/. Both arms get the same
prompt and the same PATH (this repo's pixel-truth and a Python with Pillow, both from .venv).

  python3 run_evals.py --models haiku sonnet --runs 1 --jobs 3 [--tasks t01 t02] [--arms with without]

  --label NAME      write to runs-NAME/ instead of runs/ (runs/ holds the baseline; do not overwrite it)
  --skill-dir DIR   the skill folder to test (default: skills/pixel-truth in this repo;
                    baseline-skill/ is the file the baseline measured)

Each run is a real `claude -p` session on your own account. PT_SCRATCH sets the temp folder.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SKILL_DIR = REPO / "skills" / "pixel-truth"
VENV_BIN = REPO / ".venv" / "bin"
SCRATCH = Path(os.environ.get("PT_SCRATCH") or Path(tempfile.gettempdir()) / "pixel-truth-evals")
RUNS = HERE / "runs"
TIMEOUT = 900


def make_bin() -> Path:
    b = SCRATCH / "bin"
    b.mkdir(parents=True, exist_ok=True)
    for name, target in (("pixel-truth", VENV_BIN / "pixel-truth"), ("python3", VENV_BIN / "python"), ("python", VENV_BIN / "python")):
        p = b / name
        p.write_text(f'#!/bin/sh\nexec "{target}" "$@"\n')
        p.chmod(0o755)
    return b


def run_one(job):
    task, model, arm, k, preamble, bin_dir = job
    out = RUNS / task["id"] / model / arm / f"run{k}"
    if (out / "final.txt").exists():
        return f"skip {out}"
    out.mkdir(parents=True, exist_ok=True)
    sbx = SCRATCH / "sbx" / f"{task['id']}-{model}-{arm}-{k}"
    if sbx.exists():
        shutil.rmtree(sbx)
    shutil.copytree(HERE / "fixtures" / task["id"], sbx)
    if arm == "with":
        d = sbx / ".claude" / "skills" / "pixel-truth"
        d.parent.mkdir(parents=True)
        shutil.copytree(SKILL_DIR, d, ignore=shutil.ignore_patterns("dev", ".*"))
    prompt = preamble + "\n\n" + task["prompt"]
    env = {k_: v for k_, v in os.environ.items() if k_ not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")}
    env["PATH"] = f"{bin_dir}:{env['PATH']}"
    cmd = ["claude", "-p", prompt, "--model", model, "--setting-sources", "project", "--strict-mcp-config",
           "--no-session-persistence", "--permission-mode", "bypassPermissions", "--max-budget-usd", "3",
           "--output-format", "stream-json", "--verbose"]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=sbx, env=env, capture_output=True, text=True, timeout=TIMEOUT)
        stdout, stderr, rc = r.stdout, r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        stdout, stderr, rc = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "TIMEOUT", -9
    (out / "transcript.jsonl").write_text(stdout)
    final = ""
    cost = None
    failed = False
    for line in stdout.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "result":
            final = ev.get("result") or ""
            cost = ev.get("total_cost_usd")
            failed = bool(ev.get("is_error"))
    # A session that ended on an error (a usage limit, for one) prints the error as its "result".
    # That is not an answer: do not save it, so the run is retried next time and never graded.
    if rc != 0 or failed:
        meta_note, final = (final or stderr)[-300:], ""
    else:
        meta_note = ""
    meta = {"task": task["id"], "model": model, "arm": arm, "run": k, "seconds": round(time.time() - t0, 1),
            "returncode": rc, "cost_usd": cost, "stderr_tail": stderr[-500:], "error": meta_note}
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    if final:
        (out / "final.txt").write_text(final)
    return f"done {task['id']} {model} {arm} run{k} rc={rc} {meta['seconds']}s cost={cost} final={'yes' if final else 'NO'}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["haiku", "sonnet"])
    ap.add_argument("--arms", nargs="+", default=["with", "without"])
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--first-run", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--tasks", nargs="*", default=None, help="task id prefixes, e.g. t01 t02")
    ap.add_argument("--label", default=None, help="write to runs-LABEL/ instead of runs/")
    ap.add_argument("--skill-dir", default=None, help="skill folder to test in the 'with' arm")
    a = ap.parse_args()
    global RUNS, SKILL_DIR
    if a.label:
        RUNS = HERE / f"runs-{a.label}"
    if a.skill_dir:
        SKILL_DIR = Path(a.skill_dir).resolve()
    assert (SKILL_DIR / "SKILL.md").exists(), f"no SKILL.md in {SKILL_DIR}"
    spec = json.loads((HERE / "evals.json").read_text())
    tasks = [t for t in spec["tasks"] if not a.tasks or any(t["id"].startswith(p) for p in a.tasks)]
    bin_dir = make_bin()
    jobs = [(t, m, arm, k, spec["preamble"], bin_dir) for k in range(a.first_run, a.first_run + a.runs)
            for t in tasks for m in a.models for arm in a.arms]
    print(f"{len(jobs)} runs, {a.jobs} at a time", flush=True)
    with ThreadPoolExecutor(a.jobs) as ex:
        for msg in ex.map(run_one, jobs):
            print(msg, flush=True)


if __name__ == "__main__":
    main()
