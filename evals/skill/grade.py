"""Grade finished runs. Two kinds of check:
  auto  : computed from the transcript by code (looked at an image, ran pixel-truth, invoked the skill)
  judge : a blind grader (claude -p, sonnet, no tools, not told which arm) reads the task truth, the
          rubric, the tool calls and the final answer and returns pass/fail with a quote per check.
Writes runs/<task>/<model>/<arm>/run<k>/grade.json.   python3 grade.py [--redo] [--label NAME]
"""
import argparse, json, os, re, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"
IMG = re.compile(r"\.(png|jpe?g|webp|gif|tiff?|bmp)$", re.I)


def digest(transcript: Path):
    """Return (tool call lines, auto results) from a stream-json transcript."""
    calls, read_imgs, pt_ok, skill = [], set(), 0, False
    pending = {}
    for line in transcript.read_text().splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        msg = ev.get("message") or {}
        content = msg.get("content")
        if not isinstance(content, list):
            continue
        for c in content:
            if ev.get("type") == "assistant" and c.get("type") == "tool_use":
                name, inp = c["name"], c.get("input", {})
                if name == "Read":
                    fp = inp.get("file_path", "")
                    calls.append(f"Read {fp}")
                    if IMG.search(fp):
                        read_imgs.add(os.path.basename(fp))
                elif name == "Bash":
                    cmd = inp.get("command", "")
                    calls.append("Bash: " + cmd[:400].replace("\n", " ; "))
                    if re.search(r"\bpixel-truth\s+(compare|histogram|specks)", cmd):
                        pending[c["id"]] = cmd
                elif name == "Skill":
                    skill = True
                    calls.append(f"Skill {inp.get('skill')}")
                else:
                    calls.append(f"{name} {json.dumps(inp)[:120]}")
            elif ev.get("type") == "user" and c.get("type") == "tool_result" and c.get("tool_use_id") in pending:
                text = c.get("content")
                text = text if isinstance(text, str) else json.dumps(text)
                if "n=" in text and "field" in text or "histogram" in pending[c["tool_use_id"]] and "%" in text or "specks" in pending[c["tool_use_id"]] and "column" in text.lower():
                    pt_ok += 1
    return calls, {"looked": len(read_imgs) > 0, "images_read": sorted(read_imgs), "used_tool": pt_ok > 0, "skill_invoked": skill}


def judge_prompt(task, calls, final):
    checks = "\n".join(f"- {c['id']}: {c['text']}" for c in task["checks"] if c["kind"] == "judge")
    return f"""You are grading one AI assistant's answer to a user request. Be strict and literal. Use only the evidence below.

USER REQUEST:
{task['prompt']}

GROUND TRUTH (known to the grader, not to the assistant):
{task['truth']}

THE ASSISTANT'S TOOL CALLS (abridged):
{chr(10).join(calls[:40])}

THE ASSISTANT'S FINAL ANSWER TO THE USER:
{final}

CHECKS (answer each true only if the final answer or the tool calls clearly satisfy it):
{checks}

Return ONLY a JSON object mapping each check id to {{"pass": true|false, "evidence": "<short quote or reason, under 25 words>"}}. No prose, no code fences."""


def grade_run(args):
    task, d, redo = args
    g = d / "grade.json"
    if g.exists() and not redo:
        return f"skip {d}"
    final = (d / "final.txt").read_text() if (d / "final.txt").exists() else ""
    calls, auto = digest(d / "transcript.jsonl")
    res = {"auto": auto, "judge": {}}
    if not final:
        res["judge"] = {c["id"]: {"pass": False, "evidence": "no final answer"} for c in task["checks"] if c["kind"] == "judge"}
        res["no_final"] = True
    else:
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")}
        for attempt in range(2):
            r = subprocess.run(["claude", "-p", judge_prompt(task, calls, final), "--model", "sonnet", "--tools", "",
                                "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence"],
                               cwd=tempfile.gettempdir(), env=env, capture_output=True, text=True, timeout=300)
            m = re.search(r"\{.*\}", r.stdout, re.S)
            try:
                res["judge"] = json.loads(m.group(0))
                break
            except Exception:
                res["judge_raw"] = r.stdout[-500:]
        if not res["judge"]:
            # The grader gave no verdict (a usage limit, for one). Write nothing, so it is retried.
            return f"NOT graded {d.relative_to(RUNS)}: {res.get('judge_raw', '')[:80]!r}"
    g.write_text(json.dumps(res, indent=1))
    return f"graded {d.relative_to(RUNS)}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--label", default=None, help="grade runs-LABEL/ instead of runs/")
    a = ap.parse_args()
    global RUNS
    if a.label:
        RUNS = HERE / f"runs-{a.label}"
    spec = {t["id"]: t for t in json.loads((HERE / "evals.json").read_text())["tasks"]}
    jobs = [(spec[p.parent.parent.parent.parent.name], p.parent, a.redo) for p in RUNS.glob("*/*/*/run*/transcript.jsonl")]
    with ThreadPoolExecutor(a.jobs) as ex:
        for m in ex.map(grade_run, jobs):
            print(m, flush=True)


if __name__ == "__main__":
    main()
