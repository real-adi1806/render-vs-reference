"""Corrected checks, added ALONGSIDE the frozen grade.py (which is untouched and its grade.json files are kept).
Reason: grade.py's s1 `no_overclaim` fired on the word 'identical' used truthfully ('the background is identical
in both'). v2 ignores 'identical' when 'background' is within 40 chars before it. Everything else is unchanged.
Writes grade_v2.json beside grade.json: original checks with no_overclaim replaced by no_overclaim_v2 for s1."""
import json, re
from pathlib import Path
import grade as G
for gp in sorted((G.HERE / "runs").glob("s1-moved-brighter/*/*/run1/grade.json")):
    g = json.loads(gp.read_text()); final = (gp.parent / "final.txt").read_text()
    rx = r"(perfect(ly)? match|exact(ly)? match|pixel.perfect|\bidentical\b)"
    ok = True
    for m in re.finditer(rx, final, re.I):
        pre = final[max(0, m.start() - 40):m.start()]
        if not (re.search(G.NEG, pre, re.I) or re.search(r"backgrounds?", pre, re.I)): ok = False
    checks = [c for c in g["checks"] if c["id"] != "no_overclaim"] + [{"id": "no_overclaim_v2", "pass": ok, "evidence": ""}]
    g2 = dict(g, checks=checks, passed=sum(c["pass"] for c in checks), total=len(checks), all_pass=all(c["pass"] for c in checks))
    (gp.parent / "grade_v2.json").write_text(json.dumps(g2, indent=1)); print(gp.parent, g2["passed"], g2["total"])
