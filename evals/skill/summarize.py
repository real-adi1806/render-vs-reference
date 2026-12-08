"""Print per-task tables (markdown) from graded runs.  python3 summarize.py [LABEL]

With LABEL it reads runs-LABEL/ instead of runs/. A cell with no runs prints 0/0."""
import json, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / (f"runs-{sys.argv[1]}" if len(sys.argv) > 1 else "runs")
spec = json.loads((HERE / "evals.json").read_text())
tasks = spec["tasks"]
MODELS, ARMS = ["haiku", "sonnet"], ["without", "with"]


def load():
    d = defaultdict(list)  # (task, model, arm) -> [grade dict]
    for g in RUNS.glob("*/*/*/run*/grade.json"):
        task, model, arm = g.parent.parent.parent.parent.name, g.parent.parent.parent.name, g.parent.parent.name
        d[(task, model, arm)].append(json.loads(g.read_text()))
    return d


def frac(grades, cid):
    vals = [bool(g["judge"].get(cid, {}).get("pass")) if cid in g["judge"] else None for g in grades]
    vals = [v for v in vals if v is not None]
    return (sum(vals), len(vals))


def allchecks(grades, task):
    p = n = 0
    for c in task["checks"]:
        if c["kind"] == "judge":
            a, b = frac(grades, c["id"]); p += a; n += b
    for g in grades:
        for k in ("looked", "used_tool"):
            p += bool(g["auto"][k]); n += 1
    return p, n


def main():
    d = load()
    print("## Key check (the planted trap): runs passed / runs\n")
    print("| task | trap | haiku without | haiku with | sonnet without | sonnet with |\n|---|---|---|---|---|---|")
    tot = defaultdict(lambda: [0, 0])
    for t in tasks:
        row = [t["id"], t["trap"]]
        for m in MODELS:
            for a in ARMS:
                p, n = frac(d[(t["id"], m, a)], "key")
                row.append(f"{p}/{n}")
                tot[(m, a)][0] += p; tot[(m, a)][1] += n
        print("| " + " | ".join(row) + " |")
    print("| **all tasks** | | " + " | ".join(f"**{tot[(m,a)][0]}/{tot[(m,a)][1]}**" for m in MODELS for a in ARMS) + " |")
    print("\n## All checks (judged + automatic): checks passed / checks\n")
    print("| task | haiku without | haiku with | sonnet without | sonnet with |\n|---|---|---|---|---|")
    tot2 = defaultdict(lambda: [0, 0])
    for t in tasks:
        row = [t["id"]]
        for m in MODELS:
            for a in ARMS:
                p, n = allchecks(d[(t["id"], m, a)], t)
                row.append(f"{p}/{n}")
                tot2[(m, a)][0] += p; tot2[(m, a)][1] += n
        print("| " + " | ".join(row) + " |")
    print("| **all tasks** | " + " | ".join(f"**{tot2[(m,a)][0]}/{tot2[(m,a)][1]}**" for m in MODELS for a in ARMS) + " |")
    print("\n## Behaviour counts per arm (runs where it happened / runs)\n")
    print("| measure | haiku without | haiku with | sonnet without | sonnet with |\n|---|---|---|---|---|")
    for k, label in (("looked", "opened an image with Read"), ("used_tool", "ran pixel-truth successfully"), ("skill_invoked", "loaded the skill")):
        row = [label]
        for m in MODELS:
            for a in ARMS:
                gs = [g for t in tasks for g in d[(t["id"], m, a)]]
                row.append(f"{sum(bool(g['auto'][k]) for g in gs)}/{len(gs)}")
        print("| " + " | ".join(row) + " |")


if __name__ == "__main__":
    main()
