"""Does the description trigger the skill on the right requests and not on the wrong ones?

For each query in triggers.json: a fresh temp folder with the skill at .claude/skills/pixel-truth/
and a few images, one `claude -p` session (budget capped), and a check of whether the
model called the Skill tool for pixel-truth. Same clean room as run_evals.py.

  python3 trigger_check.py [--models haiku sonnet] [--runs 1] [--jobs 3] [--label NAME] [--spec FILE]

--spec picks the query file: triggers.json (default, the ten requests the description was tuned
on) or triggers-heldout.json (six requests written afterwards and never used for tuning).

Writes triggers-<label>.json and prints one line per query. Real model calls on your own account.
"""
import argparse, json, os, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import run_evals as R

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / "triggers.json").read_text())


def run_one(job):
    q, model, k, bin_dir = job
    sbx = R.SCRATCH / "trig" / f"{q['id']}-{model}-{k}"
    if sbx.exists():
        shutil.rmtree(sbx)
    sbx.mkdir(parents=True)
    for name, src in SPEC["files"].items():
        shutil.copy(HERE / "fixtures" / src, sbx / name)
    d = sbx / ".claude" / "skills" / "pixel-truth"
    d.parent.mkdir(parents=True)
    shutil.copytree(R.SKILL_DIR, d, ignore=shutil.ignore_patterns("dev", ".*"))
    env = {k_: v for k_, v in os.environ.items() if k_ not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")}
    env["PATH"] = f"{bin_dir}:{env['PATH']}"
    cmd = ["claude", "-p", q["prompt"], "--model", model, "--setting-sources", "project", "--strict-mcp-config",
           "--no-session-persistence", "--permission-mode", "bypassPermissions",
           "--max-budget-usd", "0.5", "--output-format", "stream-json", "--verbose"]
    try:
        out = subprocess.run(cmd, cwd=sbx, env=env, capture_output=True, text=True, timeout=300).stdout
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
    fired, cost = False, None
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "result":
            cost = ev.get("total_cost_usd")
        for c in ((ev.get("message") or {}).get("content") or []):
            if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") == "Skill" \
                    and "pixel-truth" in str(c.get("input", {}).get("skill", "")):
                fired = True
    return {"id": q["id"], "model": model, "run": k, "should_trigger": q["should_trigger"], "triggered": fired,
            "correct": fired == q["should_trigger"], "cost_usd": cost}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["haiku", "sonnet"])
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--label", default="current")
    ap.add_argument("--skill-dir", default=None)
    ap.add_argument("--spec", default="triggers.json")
    a = ap.parse_args()
    global SPEC
    SPEC = json.loads((HERE / a.spec).read_text())
    if a.skill_dir:
        R.SKILL_DIR = Path(a.skill_dir).resolve()
    bin_dir = R.make_bin()
    jobs = [(q, m, k, bin_dir) for q in SPEC["queries"] for m in a.models for k in range(1, a.runs + 1)]
    with ThreadPoolExecutor(a.jobs) as ex:
        results = list(ex.map(run_one, jobs))
    for r in results:
        print(f"{'ok  ' if r['correct'] else 'MISS'} {r['id']:<22} {r['model']:<7} should={r['should_trigger']!s:<5} triggered={r['triggered']}")
    ok = sum(r["correct"] for r in results)
    print(f"{ok}/{len(results)} as intended")
    (HERE / f"triggers-{a.label}.json").write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
