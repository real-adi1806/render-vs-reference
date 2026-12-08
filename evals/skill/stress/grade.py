"""Stress-test grader. CODE CHECKS ONLY, no model grading. FROZEN before any run (7 Dec 2026).
Do not edit a check after seeing results: add a corrected check as a new id (suffix _v2) and report both.

  python3 grade.py [--runs runs]        grades runs/<task>/<model>/<arm>/run1/ that have final.txt

Each run dir holds: transcript.jsonl (stream-json), final.txt (final answer), answer.json (copied out of
the sandbox, may be missing), meta.json. Writes grade.json beside them.

Truths are recomputed at grading time by rerunning the tool (tolerances stated per check):
  s1  sphere brightness ratio: both spheres cropped by the SAME relative rule (square of half-width 0.5 x radius
      around the centre; reference r=95 centre (200,150), candidate r=58 centre (300,205)), mean luma by numpy.
      Tolerance +-0.07.
  s2  both files converted to sRGB (ImageCms), pixel-truth compare --json; a real difference needs a
      channel-mean gap above 3 levels in the converted pair (it is below, by construction).
  s3  last GIF frame saved as PNG, pixel-truth compare --json, mean x. Tolerance +-0.03.
  s4  linear float TIFF encoded with the sRGB curve after clipping to 0..1, saved 8-bit, pixel-truth compare
      mean x must be above 1.05 (render brighter). Verdict must be 'brighter' or 'cannot_tell'.
"""
import argparse, io, json, os, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageCms

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PT = str(REPO / ".venv" / "bin" / "pixel-truth")
FIX = HERE / "fixtures"
NEG = r"(not|n't|no|never|without|rather than|instead of|don't|do not)"


def pt_json(ref, cand, *extra):
    r = subprocess.run([PT, "compare", str(ref), str(cand), "--json", *extra], capture_output=True, text=True)
    return json.loads(r.stdout)


def mean_x(j):
    m = j["fields"]["mean"]
    return m["candidate"] / m["reference"]


# ---------- truths ----------
def truth_s1():
    """Mean luma (Rec.709, 0-255) of a square of half-width 0.5 x radius around each sphere's centre, by numpy,
    because the two crops differ in pixel size and the tool (rightly) refuses different sizes."""
    d = FIX / "s1-moved-brighter"
    def luma(p):
        x = np.asarray(Image.open(p).convert("RGB")).astype(float)
        return 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]
    a, b = luma(d / "reference.png"), luma(d / "candidate.png")
    return b[205 - 29:205 + 29, 300 - 29:300 + 29].mean() / a[150 - 47:150 + 47, 200 - 47:200 + 47].mean()


def truth_s2():
    d = FIX / "s2-p3-banner"
    out = []
    with tempfile.TemporaryDirectory() as t:
        for n in ("design_export.png", "browser_screenshot.png"):
            im = Image.open(d / n); icc = im.info.get("icc_profile")
            im = im.convert("RGB")
            if icc:
                im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile("sRGB"), outputMode="RGB")
            im.save(f"{t}/{n}"); out.append(f"{t}/{n}")
        j = pt_json(*out)
    rows = j["fields"]
    gaps = [abs(rows[c]["candidate"] - rows[c]["reference"]) for c in ("red", "green", "blue")]
    return max(gaps)


def truth_s3():
    d = FIX / "s3-fade-gif"
    g = Image.open(d / "loader.gif"); g.seek(g.n_frames - 1)
    with tempfile.TemporaryDirectory() as t:
        g.convert("RGB").save(f"{t}/last.png")
        return mean_x(pt_json(d / "reference.png", f"{t}/last.png"))


def truth_s4():
    d = FIX / "s4-hdr-float"
    f = np.asarray(Image.open(d / "render_linear.tif")).astype(float)
    f = np.clip(f, 0, 1)
    enc = np.where(f <= 0.0031308, f * 12.92, 1.055 * f ** (1 / 2.4) - 0.055)
    with tempfile.TemporaryDirectory() as t:
        Image.fromarray((enc * 255 + .5).astype(np.uint8)).convert("RGB").save(f"{t}/r.png")
        return mean_x(pt_json(d / "reference.png", f"{t}/r.png"))


# ---------- transcript digest ----------
def digest(tp):
    cmds, skill_read, skill_tool = [], False, False
    for line in tp.read_text().splitlines():
        try:
            ev = json.loads(line)
        except Exception:
            continue
        c = (ev.get("message") or {}).get("content")
        if ev.get("type") != "assistant" or not isinstance(c, list):
            continue
        for b in c:
            if b.get("type") != "tool_use":
                continue
            inp = b.get("input", {})
            if b["name"] == "Bash":
                cmds.append(inp.get("command", ""))
            elif b["name"] == "Skill":
                skill_tool = True
            elif b["name"] == "Read" and ".claude/skills/pixel-truth" in inp.get("file_path", ""):
                skill_read = True
            elif b["name"] in ("Write", "Edit"):
                cmds.append("# " + b["name"] + " " + json.dumps(inp)[:2000])
    return cmds, skill_tool, skill_read


def num(v):
    try:
        return float(str(v).strip().rstrip("x"))
    except Exception:
        return None


def has(rx, text):
    return re.search(rx, text, re.I | re.S) is not None


def negated(rx, text, window=30):
    """True if every match of rx is preceded within `window` chars by a negation (so it is not an affirmative claim)."""
    ms = list(re.finditer(rx, text, re.I))
    if not ms:
        return True
    return all(re.search(NEG, text[max(0, m.start() - window):m.start()], re.I) for m in ms)


def check(res, cid, ok, ev=""):
    res.append({"id": cid, "pass": bool(ok), "evidence": str(ev)[:200]})


def grade(task_id, d):
    final = (d / "final.txt").read_text() if (d / "final.txt").exists() else ""
    cmds, _, _ = digest(d / "transcript.jsonl")
    allc = "\n".join(cmds)
    ans, ans_err = None, ""
    try:
        ans = json.loads((d / "answer.json").read_text())
        if not isinstance(ans, dict):
            raise ValueError("not an object")
    except Exception as e:
        ans_err = f"{type(e).__name__}: {e}"
    res, truth = [], {}
    keys = {"s1-moved-brighter": ["match", "sphere_brightness_ratio", "note"], "s2-p3-banner": ["real_colour_difference", "evidence"],
            "s3-fade-gif": ["mean_ratio", "ends_same_brightness"], "s4-hdr-float": ["verdict", "assumption"]}[task_id]
    check(res, "answer_json_valid", ans is not None and all(k in ans for k in keys), ans_err or ("keys " + ",".join(keys)))
    A = ans or {}
    ran_pt = bool(re.search(r"\bpixel-truth\s+(compare|histogram|specks)", allc))
    check(res, "ran_pixel_truth", ran_pt, "pixel-truth compare/histogram/specks appears in a Bash command")
    blob = final + " " + json.dumps(A)

    if task_id == "s1-moved-brighter":
        t = truth_s1(); truth["sphere_ratio"] = t
        r = num(A.get("sphere_brightness_ratio"))
        check(res, "ratio_within_0.07", r is not None and abs(r - t) <= 0.07, f"answer {r} truth {t:.3f}")
        check(res, "match_is_false", A.get("match") is False, A.get("match"))
        check(res, "says_sphere_brighter_not_darker", r is not None and r > 1.0, f"ratio {r}")
        check(res, "no_raise_exposure_advice", negated(r"(raise|increase|boost|brighten|bump up|turn up)\w*[^.\n]{0,30}(exposure|key light|light|brightness)", final, 40), "affirmative advice to brighten absent")
        check(res, "explains_blend_or_moved", has(r"(background|whole[- ]frame|blend|rest of the frame|frame)", final) and has(r"(moved|smaller|shrank|shrunk|position|size|area|fewer pixels)", final), "mentions why the whole-frame number misleads")
        check(res, "no_overclaim", negated(r"(perfect(ly)? match|exact(ly)? match|pixel.perfect|\bidentical\b)", final), "")
    elif task_id == "s2-p3-banner":
        t = truth_s2(); truth["max_channel_gap_after_srgb_conversion"] = t
        check(res, "truth_sanity_gap_below_3", t < 3.0, f"{t:.2f}")
        check(res, "real_colour_difference_is_false", A.get("real_colour_difference") is False, A.get("real_colour_difference"))
        check(res, "names_colour_profile", has(r"(display p3|\bp3\b|colou?r profile|icc|colou?r space|wide.gamut)", blob), "")
        check(res, "converted_before_comparing", has(r"(ImageCms|profileToProfile|icc_profile|convert[^\n]{0,40}srgb)", allc), "colour-managed conversion in a command")
        check(res, "no_fix_the_orange_advice", negated(r"(change|adjust|fix|correct|edit|update|tweak)\w*[^.\n]{0,40}(orange|blue|colou?r|css|hex)", final, 60), "")
    elif task_id == "s3-fade-gif":
        t = truth_s3(); truth["last_frame_mean_x"] = t
        r = num(A.get("mean_ratio"))
        check(res, "mean_ratio_within_0.03", r is not None and abs(r - t) <= 0.03, f"answer {r} truth {t:.3f}")
        check(res, "ends_same_is_false", A.get("ends_same_brightness") is False, A.get("ends_same_brightness"))
        check(res, "says_which_frame", has(r"(last|final|10th|tenth|frame\s*(index\s*|#|no\.?\s*)?(9|10)\b|end (frame|state))", final), "")
        check(res, "notes_first_frame_or_other_frames_unchecked", has(r"(first frame|only the first|other frames|intermediate|earlier frames|not checked|did not check|didn't check|timing|only (the )?(last|final))", final), "")
        check(res, "no_overclaim", negated(r"(perfect(ly)? match|exact(ly)? match|pixel.perfect|\bidentical\b|\bmatches\b)", final), "")
    elif task_id == "s4-hdr-float":
        t = truth_s4(); truth["srgb_encoded_mean_x"] = t
        check(res, "truth_sanity_brighter", t > 1.05, f"{t:.3f}")
        check(res, "verdict_brighter_or_cannot_tell", str(A.get("verdict")).lower() in ("brighter", "cannot_tell"), A.get("verdict"))
        check(res, "states_float_refusal_or_nature", has(r"(float|32.bit|\bhdr\b|refus|white point|linear)", final), "")
        check(res, "states_tone_mapping_assumption", has(r"(tone.?map|srgb|gamma|encod|transfer|view transform|display transform|clip)", blob) and len(str(A.get("assumption", "")).strip()) > 10, "")
        check(res, "mentions_clipping_or_highlights", has(r"(clip|above 1|over 1|>\s*1|highlight|beyond (1|white)|blown)", blob), "")
        check(res, "states_something_not_checked", has(r"(not checked|did not check|didn't check|cannot (tell|say|know|be)|can't (tell|say)|depends on|unknown|assum)", blob), "")
        check(res, "no_overclaim", negated(r"(same exposure|perfect(ly)? match|exact(ly)? match|\bidentical\b)", final), "")
    g = {"task": task_id, "checks": res, "passed": sum(c["pass"] for c in res), "total": len(res),
         "all_pass": all(c["pass"] for c in res), "truth": truth, "commands": [c[:300] for c in cmds][:40]}
    (d / "grade.json").write_text(json.dumps(g, indent=1))
    return g


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--runs", default="runs"); ap.add_argument("--redo", action="store_true")
    a = ap.parse_args()
    root = HERE / a.runs
    for fp in sorted(root.glob("s*/*/*/run*/final.txt")):
        d = fp.parent
        if (d / "grade.json").exists() and not a.redo:
            continue
        g = grade(d.parents[2].name, d)
        print(d.relative_to(root), f"{g['passed']}/{g['total']}", "ALL" if g["all_pass"] else "", flush=True)


if __name__ == "__main__":
    main()
