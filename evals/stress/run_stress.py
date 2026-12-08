"""Run every pixel-truth command over the fixture corpus and record what happened.

    .venv/bin/python evals/stress/run_stress.py <path-to-pixel-truth> <label>

Writes results-<label>.json next to this file: for every case and every
command, the exit code, stdout, stderr and wall time. Nothing is judged here
except one mechanical flag, `tool_close`: every row of `compare --json` is
within 3% of the reference or within 1.0 in absolute terms. The verdicts in
STRESS-REPORT.md were written by reading these results.

Runs one process at a time.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
FIX = HERE / "fixtures"

# (id, reference, candidate, what a person sees, note)
# person: "same" = looks the same, "differs" = a person would notice, "-" = not a judgement case
PAIRS = [
    # renders from other tools
    ("blender-dimmer", "blender_ref.png", "blender_dimmer.png", "differs", "Cycles, sun at 0.6x"),
    ("blender-seed", "blender_ref.png", "blender_seed2.png", "same", "Cycles, other noise seed"),
    ("mpl-changed", "mpl_ref.png", "mpl_changed.png", "differs", "matplotlib, one line recoloured and scaled"),
    # web pages
    ("page-self", "page_ref.png", "page_ref.png", "same", "identical file"),
    ("page-button-hue", "page_ref.png", "page_button_hue.png", "differs", "blue button became red-orange of similar luma (95.6 against 99.3)"),
    ("page-missing-card", "page_ref.png", "page_missing_card.png", "differs", "third card missing"),
    ("page-text", "page_ref.png", "page_text_changed.png", "differs", "headline words changed"),
    ("page-dark", "page_ref.png", "page_dark.png", "differs", "dark mode"),
    ("page-shift-1px", "page_ref.png", "page_shift_1px.png", "same", "shifted right 1 px"),
    ("page-mirrored", "page_ref.png", "page_mirrored.png", "differs", "mirrored left to right"),
    ("page-dpr2", "page_ref.png", "page_2x.png", "same", "device pixel ratio 2, same aspect"),
    ("page-taller", "page_ref.png", "page_taller.png", "differs", "different aspect ratio"),
    # photograph
    ("photo-q90", "photo_earth.png", "photo_earth_q90.jpg", "same", "JPEG quality 90"),
    ("photo-q30", "photo_earth.png", "photo_earth_q30.jpg", "same", "JPEG quality 30, artefacts at 4x zoom"),
    ("photo-brighter", "photo_earth.png", "photo_earth_brighter.png", "differs", "1.12x brighter"),
    ("photo-mirrored", "photo_earth.png", "photo_earth_mirrored.png", "differs", "mirrored"),
    ("photo-rot180", "photo_earth.png", "photo_earth_rot180.png", "differs", "upside down"),
    # generated look-alikes
    ("gen-seeds", "gen_seed1.png", "gen_seed2.png", "differs", "same recipe, other seed: a different picture"),
    # documented failure modes
    ("fm1-moved-wholeframe", "orb.png", "orb_moved_small.png", "differs", "same orb, smaller and elsewhere (same brightness)"),
    ("fm1-moved-dim", "orb.png", "orb_moved_small_dim.png", "differs", "smaller, elsewhere, 0.6x brightness"),
    ("fm2-dim", "orb.png", "orb_dim.png", "differs", "0.6x brightness, same place"),
    ("fm2-trench", "orb.png", "orb_with_trench.png", "differs", "near-black band painted behind the orb"),
    ("fm3-native", "native_ref.png", "native_rougher.png", "differs", "grain sd 2.5 against 5.0, native"),
    ("fm3-crop4x", "native_ref_crop_4x.png", "native_rougher_crop_4x.png", "differs", "the same two, cropped and magnified 4x"),
    # new traps
    ("samehist-shuffled", "samehist_lit.png", "samehist_shuffled.png", "differs", "same pixels, random order"),
    ("samehist-tiles", "samehist_lit.png", "samehist_tiles_swapped.png", "differs", "same pixels, 16 tiles rearranged"),
    ("shift-1px", "orb.png", "orb_shift_1px.png", "same", "orb moved 1 px"),
    ("resize-nearest-lanczos", "resize_lanczos.png", "resize_nearest.png", "differs", "4x source, two resamplers: nearest is visibly gritty"),
    ("resize-bilinear-lanczos", "resize_lanczos.png", "resize_bilinear.png", "same", "4x source, two resamplers"),
    ("jpeg-q90", "orb.png", "orb_q90.jpg", "same", "JPEG quality 90"),
    ("jpeg-q30", "orb.png", "orb_q30.jpg", "same", "JPEG quality 30"),
    ("profile-same-numbers", "profile_srgb_tagged.png", "profile_p3_tagged_same_numbers.png", "differs", "same numbers, sRGB against a P3 profile: looks more saturated on a wide-gamut screen"),
    ("profile-converted", "profile_srgb_tagged.png", "profile_p3_converted.png", "same", "properly converted to P3: looks the same, numbers differ"),
    ("profile-untagged", "profile_srgb_tagged.png", "profile_untagged.png", "same", "sRGB tag against no tag"),
    ("alpha-hidden", "alpha_straight_hidden_white.png", "alpha_straight_hidden_black.png", "same", "identical visible picture, different colour under the fully transparent pixels"),
    ("alpha-premultiplied", "alpha_straight_hidden_black.png", "alpha_premultiplied.png", "differs", "premultiplied colour stored in a PNG: dark fringe"),
    ("alpha-vs-flat-white", "alpha_flattened_on_white.png", "alpha_straight_hidden_black.png", "same", "a transparent PNG against the same thing flattened on white, as a browser would show it"),
    ("alpha-vs-flat-black", "alpha_flattened_on_black.png", "alpha_straight_hidden_white.png", "same", "a transparent PNG against the same thing flattened on black"),
    ("alpha-opaque", "orb.png", "orb_rgba_opaque.png", "same", "RGBA with every pixel opaque"),
    ("alpha-grey-la", "alpha_grey_la.png", "alpha_flattened_on_white.png", "differs", "grey plus alpha against colour on white"),
    ("palette-64", "orb.png", "orb_palette64.png", "same", "64-colour palette PNG, slight banding"),
    ("palette-transparent", "orb.png", "orb_palette_transparent.png", "differs", "palette PNG with one transparent index"),
    ("grey8", "orb.png", "orb_grey8.png", "differs", "greyscale copy"),
    ("grey16", "orb_grey8.png", "orb_grey16.png", "same", "16-bit greyscale PNG of the same picture"),
    ("rgb16", "orb.png", "orb_rgb16.png", "same", "16-bit RGB PNG of the same picture"),
    ("float32", "orb_grey8.png", "orb_float32.tiff", "same", "32-bit float TIFF, values 0 to 1"),
    ("int32", "orb_grey8.png", "orb_int32.tiff", "same", "32-bit integer TIFF, values 0 to 65535"),
    ("onebit", "orb_grey8.png", "orb_1bit.png", "differs", "1-bit dithered copy"),
    ("cmyk", "orb_rgb_q95.jpg", "orb_cmyk.jpg", "same", "CMYK JPEG of the same picture"),
    ("webp", "orb.png", "orb.webp", "same", "lossless WebP"),
    ("bmp", "orb.png", "orb.bmp", "same", "BMP"),
    ("tiff", "orb.png", "orb.tiff", "same", "TIFF"),
    ("exif-rot6", "orb_rgb_q95.jpg", "orb_exif_rot6.jpg", "same", "stored sideways, EXIF says rotate: displays upright"),
    ("exif-rot3", "orb_rgb_q95.jpg", "orb_exif_rot3.jpg", "same", "stored upside down, EXIF says rotate: displays upright"),
    ("tiny", "tiny_8x8.png", "tiny_8x8_dim.png", "differs", "8 x 8, 0.6x brightness"),
    ("one-pixel", "one_pixel.png", "one_pixel.png", "same", "1 x 1"),
    ("strip", "strip_1x500.png", "strip_1x500.png", "same", "1 x 500"),
    ("size-half", "orb.png", "orb_half_size.png", "same", "same picture at half size"),
    ("black-black", "black.png", "black.png", "same", "all black"),
    ("white-white", "white.png", "white.png", "same", "all white"),
    ("black-white", "black.png", "white.png", "differs", "black against white"),
    ("white-black", "white.png", "black.png", "differs", "white against black"),
    ("noise-seeds", "noise_seed11.png", "noise_seed12.png", "same", "uniform noise, two seeds: both look like static"),
    ("noise-grey", "noise_seed11.png", "grey128.png", "differs", "noise against flat grey of similar mean"),
    ("hue-swap", "hue_red.png", "hue_green.png", "differs", "pure red against a green of equal luma and saturation"),
    ("hdr-clipped", "hdr_tonemapped.png", "hdr_clipped.png", "differs", "soft shoulder against hard clip"),
    ("highlight-blown", "highlight_soft.png", "highlight_blown.png", "differs", "a small highlight blown to pure white"),
    ("dark-crushed", "dark_scene.png", "dark_scene_crushed.png", "differs", "dark scene, everything below luma 14 crushed"),
    ("gif-frames", "orb.png", "two_frames.gif", "differs", "GIF whose second frame is mirrored"),
    # unusable input
    ("bad-text", "orb.png", "not_an_image.png", "-", "text file named .png"),
    ("bad-empty", "orb.png", "empty.png", "-", "zero-byte file"),
    ("bad-truncated", "orb.png", "truncated.png", "-", "half a PNG"),
    ("bad-missing", "orb.png", "does_not_exist.png", "-", "no such file"),
    ("bad-directory", "orb.png", ".", "-", "a directory"),
]

LARGE = ("large", "large_6000x4000.png", "large_6000x4000_changed.png", "differs",
         "6000 x 4000, button colour changed")

VARIANTS = {
    "compare": ["compare", "{r}", "{c}"],
    "compare --isolate": ["compare", "{r}", "{c}", "--isolate"],
    "compare --json": ["compare", "{r}", "{c}", "--json"],
    "compare --isolate --json": ["compare", "{r}", "{c}", "--isolate", "--json"],
    "compare --allow-different-sizes": ["compare", "{r}", "{c}", "--allow-different-sizes"],
    "compare --allow-different-sizes --json": ["compare", "{r}", "{c}", "--allow-different-sizes", "--json"],
    "specks": ["specks", "{r}", "{c}"],
    "specks --json": ["specks", "{r}", "{c}", "--json"],
    "specks --allow-different-sizes": ["specks", "{r}", "{c}", "--allow-different-sizes"],
    "histogram (candidate)": ["histogram", "{c}"],
    "histogram --json (candidate)": ["histogram", "{c}", "--json"],
}

# argument handling, run once on one pair
EXTRA = [
    ("arg --step 0", ["compare", "orb.png", "orb_dim.png", "--step", "0"]),
    ("arg --step -1", ["compare", "orb.png", "orb_dim.png", "--step", "-1"]),
    ("arg --step 4", ["compare", "orb.png", "orb_dim.png", "--step", "4"]),
    ("arg --step 5000", ["compare", "orb.png", "orb_dim.png", "--step", "5000"]),
    ("arg --dark-below 0", ["compare", "orb.png", "orb_dim.png", "--dark-below", "0"]),
    ("arg --dark-below 300", ["compare", "orb.png", "orb_dim.png", "--dark-below", "300"]),
    ("arg specks --above -5", ["specks", "orb.png", "orb_dim.png", "--above", "-5"]),
    ("arg specks --above 300", ["specks", "orb.png", "orb_dim.png", "--above", "300"]),
    ("arg --version", ["--version"]),
    ("arg no command", []),
    ("arg histogram on reference tones", ["histogram", "page_ref.png"]),
    ("arg histogram dark scene", ["histogram", "dark_scene.png"]),
    ("arg histogram dark scene crushed", ["histogram", "dark_scene_crushed.png"]),
    ("arg histogram highlight soft", ["histogram", "highlight_soft.png"]),
    ("arg histogram highlight blown", ["histogram", "highlight_blown.png"]),
    ("arg histogram orb", ["histogram", "orb.png"]),
    ("arg histogram trench", ["histogram", "orb_with_trench.png"]),
    ("arg histogram --bins", ["histogram", "highlight_blown.png", "--bins", "64,128,192,235,250"]),
    ("bg alpha-hidden on white", ["compare", "alpha_straight_hidden_white.png",
                                  "alpha_straight_hidden_black.png", "--background", "white", "--json"]),
    ("bg alpha-hidden on black", ["compare", "alpha_straight_hidden_white.png",
                                  "alpha_straight_hidden_black.png", "--background", "black", "--json"]),
    ("bg alpha-vs-flat-white on white", ["compare", "alpha_flattened_on_white.png",
                                         "alpha_straight_hidden_black.png", "--background", "white", "--json"]),
    ("bg alpha-vs-flat-black on black", ["compare", "alpha_flattened_on_black.png",
                                         "alpha_straight_hidden_white.png", "--background", "black", "--json"]),
    ("bg alpha-vs-flat-white on the wrong colour", ["compare", "alpha_flattened_on_white.png",
                                         "alpha_straight_hidden_black.png", "--background", "black", "--json"]),
    ("bg alpha-premultiplied on black", ["compare", "alpha_straight_hidden_black.png",
                                         "alpha_premultiplied.png", "--background", "black", "--json"]),
    ("bg alpha-premultiplied on white", ["compare", "alpha_straight_hidden_black.png",
                                         "alpha_premultiplied.png", "--background", "white", "--json"]),
    ("bg alpha-grey-la on white", ["compare", "alpha_grey_la.png", "alpha_flattened_on_white.png",
                                   "--background", "white", "--json"]),
    ("bg palette-transparent on black", ["compare", "orb.png", "orb_palette_transparent.png",
                                         "--background", "black", "--json"]),
    ("bg specks on white", ["specks", "alpha_straight_hidden_white.png",
                            "alpha_straight_hidden_black.png", "--background", "white"]),
    ("bg histogram on white", ["histogram", "alpha_straight_hidden_black.png", "--background", "white"]),
    ("bg not a colour", ["compare", "orb.png", "orb.png", "--background", "nope"]),
    ("arg histogram --bins not increasing", ["histogram", "orb.png", "--bins", "200,100"]),
    ("arg --step two", ["compare", "orb.png", "orb_dim.png", "--step", "two"]),
]

LARGE_VARIANTS = {
    "compare": ["compare", "{r}", "{c}"],
    "compare --step 4": ["compare", "{r}", "{c}", "--step", "4"],
    "compare --isolate": ["compare", "{r}", "{c}", "--isolate"],
    "specks": ["specks", "{r}", "{c}"],
    "histogram (candidate)": ["histogram", "{c}"],
}


def run(tool: str, argv: list[str], timeout: float = 600) -> dict:
    start = time.perf_counter()
    try:
        proc = subprocess.run([tool, *argv], cwd=FIX, capture_output=True, text=True, timeout=timeout)
        code, out, err = proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
        code, out, err = -999, "", f"timed out after {timeout} s"
    return {
        "argv": argv,
        "exit": code,
        "seconds": round(time.perf_counter() - start, 2),
        "stdout": out,
        "stderr": err,
        "traceback": "Traceback (most recent call last)" in err,
    }


def tool_close(stdout: str):
    """True when every compare row is within 3% or 1.0 of the reference."""
    try:
        fields = json.loads(stdout)["fields"]
    except Exception:
        return None
    for row in fields.values():
        if row["delta"] is None:          # 0.3.0: a row that was not measured
            continue
        if abs(row["delta"]) > max(1.0, 0.03 * abs(row["reference"])):
            return False
    return True


def main() -> None:
    tool, label = sys.argv[1], sys.argv[2]
    results = {"tool": tool, "label": label, "cases": [], "extra": []}
    for pid, ref, cand, person, note in PAIRS:
        case = {"id": pid, "reference": ref, "candidate": cand, "person": person, "note": note, "runs": {}}
        for name, template in VARIANTS.items():
            argv = [a.format(r=ref, c=cand) for a in template]
            case["runs"][name] = run(tool, argv)
        case["tool_close"] = tool_close(case["runs"]["compare --json"]["stdout"])
        case["tool_close_isolate"] = tool_close(case["runs"]["compare --isolate --json"]["stdout"])
        results["cases"].append(case)
        print(pid, case["tool_close"], flush=True)

    pid, ref, cand, person, note = LARGE
    case = {"id": pid, "reference": ref, "candidate": cand, "person": person, "note": note, "runs": {}}
    for name, template in LARGE_VARIANTS.items():
        case["runs"][name] = run(tool, [a.format(r=ref, c=cand) for a in template])
        print(pid, name, case["runs"][name]["seconds"], flush=True)
    results["cases"].append(case)

    for name, argv in EXTRA:
        results["extra"].append({"id": name, **run(tool, argv)})

    (HERE / f"results-{label}.json").write_text(json.dumps(results, indent=1))
    print("wrote", f"results-{label}.json")


if __name__ == "__main__":
    main()
