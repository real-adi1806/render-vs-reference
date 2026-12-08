"""Put every graded round side by side.  python3 compare_rounds.py [--tasks t02 t08]

Rounds (each cell is runs passed / runs that exist, so a round that ran fewer tasks shows it):
  none     runs/           without arm   no skill
  old      runs/           with arm      the skill before the polish (baseline-skill/)
  draft    runs-polish/    with arm      the rewrite as first measured (measured-skill/)
  shipped  runs-shipped/   with arm      the text in skills/pixel-truth/ now

Reads only grade.json, meta.json and final.txt, so it works on a fresh clone.
"""
import argparse, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROUNDS = [("none", "runs", "without"), ("old", "runs", "with"),
          ("draft", "runs-polish", "with"), ("shipped", "runs-shipped", "with")]
MODELS = ["haiku", "sonnet"]
# One word list for every round. A final answer "says what was not checked" if any of these appears.
CAVEAT = re.compile(r"not checked|did not check|didn't check|not verified|cannot confirm|can't confirm|"
                    r"unchecked|not measured|not compared|was not tested", re.I)
spec = json.loads((HERE / "evals.json").read_text())
CHECK_IDS = {t["id"]: {c["id"] for c in t["checks"]} for t in spec["tasks"]}


def runs(folder, task, model, arm):
    out = []
    for d in sorted((HERE / folder / task / model / arm).glob("run*")):
        if (d / "grade.json").exists() and (d / "final.txt").exists():
            g = json.loads((d / "grade.json").read_text())
            # Count only the checks the task defines: the grader once returned an extra key of its own.
            g["judge"] = {k: v for k, v in g["judge"].items() if k in CHECK_IDS[task]}
            out.append((g, json.loads((d / "meta.json").read_text()), (d / "final.txt").read_text()))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", nargs="*", default=None, help="task id prefixes; default all")
    a = ap.parse_args()
    tasks = [t for t in spec["tasks"] if not a.tasks or any(t["id"].startswith(p) for p in a.tasks)]
    cols = [(m, r) for m in MODELS for r in ROUNDS]
    head = "| " + " | ".join(f"{m}: {r[0]}" for m, r in cols) + " |"
    print("## Key check (the planted trap): runs passed / runs\n")
    print("| task " + head + "\n|" + "---|" * (len(cols) + 1))
    tot = {c: [0, 0] for c in cols}
    data = {}
    for t in tasks:
        row = [t["id"]]
        for c in cols:
            m, (_, folder, arm) = c
            rs = data[(t["id"], c)] = runs(folder, t["id"], m, arm)
            p = sum(bool(g["judge"].get("key", {}).get("pass")) for g, _, _ in rs)
            tot[c][0] += p; tot[c][1] += len(rs)
            row.append(f"{p}/{len(rs)}")
        print("| " + " | ".join(row) + " |")
    print("| **all** | " + " | ".join(f"**{tot[c][0]}/{tot[c][1]}**" for c in cols) + " |")

    def count(fn):
        cells = []
        for c in cols:
            rs = [r for t in tasks for r in data[(t["id"], c)]]
            p, n = fn(rs)
            cells.append(f"{p}/{n}")
        return cells

    def judged(rs):
        v = [bool(x.get("pass")) for g, _, _ in rs for x in g["judge"].values()]
        return sum(v), len(v)

    print("\n## Other counts\n")
    print("| measure " + head + "\n|" + "---|" * (len(cols) + 1))
    rows = [("judged checks passed", judged),
            ("opened an image with Read", lambda rs: (sum(g["auto"]["looked"] for g, _, _ in rs), len(rs))),
            ("ran pixel-truth and got a table", lambda rs: (sum(g["auto"]["used_tool"] for g, _, _ in rs), len(rs))),
            ("loaded the skill", lambda rs: (sum(g["auto"]["skill_invoked"] for g, _, _ in rs), len(rs))),
            ("final answer says what was not checked", lambda rs: (sum(bool(CAVEAT.search(f)) for _, _, f in rs), len(rs)))]
    for label, fn in rows:
        print(f"| {label} | " + " | ".join(count(fn)) + " |")
    cost = []
    for c in cols:
        rs = [r for t in tasks for r in data[(t["id"], c)]]
        cost.append(f"${sum(m.get('cost_usd') or 0 for _, m, _ in rs):.3f}")
    print("| reported cost of those runs | " + " | ".join(cost) + " |")


if __name__ == "__main__":
    main()
