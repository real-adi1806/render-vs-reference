"""Code-only trigger grading: loaded = a Skill tool call naming pixel-truth, or a Read of .claude/skills/pixel-truth/."""
import json, re
from pathlib import Path
H = Path(__file__).resolve().parent
spec = {p["id"]: p for p in json.loads((H / "triggers.json").read_text())["prompts"]}
out = []
for pid, p in spec.items():
    tp = H / "triggers" / pid / "transcript.jsonl"
    loaded = False
    for line in tp.read_text().splitlines():
        try: ev = json.loads(line)
        except Exception: continue
        c = (ev.get("message") or {}).get("content")
        if ev.get("type") != "assistant" or not isinstance(c, list): continue
        for b in c:
            if b.get("type") != "tool_use": continue
            i = b.get("input", {})
            if b["name"] == "Skill" and "pixel-truth" in json.dumps(i): loaded = True
            if b["name"] == "Read" and ".claude/skills/pixel-truth" in i.get("file_path", ""): loaded = True
    g = {"id": pid, "should_load": p["should_load"], "loaded": loaded, "correct": loaded == p["should_load"]}
    (H / "triggers" / pid / "grade.json").write_text(json.dumps(g, indent=1)); out.append(g)
    print(g)
print("correct", sum(g["correct"] for g in out), "of", len(out))
