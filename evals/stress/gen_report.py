"""Write STRESS-REPORT.md from the two result files.

    .venv/bin/python evals/stress/gen_report.py

Every number in the tables is read from results-baseline-0.2.0.json and
results-after-0.3.0.json, which hold the full stdout and stderr of every
command. Only the verdicts and the prose are written by hand, below.
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path

HERE = Path(__file__).parent
BASE = json.loads((HERE / "results-baseline-0.2.0.json").read_text())
AFTER = json.loads((HERE / "results-after-0.3.0.json").read_text())
BASE_CASES = {c["id"]: c for c in BASE["cases"]}

OK, FIXED, LIMIT = "OK", "defect fixed", "known limit"

# case id -> (verdict, why). Written by reading the results, not computed.
VERDICTS = {
    "blender-dimmer": (f"{FIXED}, {LIMIT}", "Whole frame is right (mean 0.79x). With --isolate a patch of lit floor joined the outline on the reference only, so different parts of the ball were measured and mean read equal. 0.3.0 prints both boxes and warns that their shapes differ. The outline itself is not fixed: D7, L1."),
    "blender-seed": (OK, "Two noise seeds of one render read the same."),
    "mpl-changed": (LIMIT, "One chart line recoloured and scaled. Every row is within 3% and the cell gap is small: thin lines on a white page are a few percent of any cell. L2."),
    "page-self": (OK, "Identical files, all deltas 0."),
    "page-button-hue": (FIXED, "Every 0.2.0 row within 0.11. 0.3.0: the cell gap names the cell and the channel. D5."),
    "page-missing-card": (FIXED, "0.2.0 moved mean by 1.6% and nothing else. 0.3.0: the cell gap points at the corner where the card was. D5."),
    "page-text": (LIMIT, "Reworded headline: no row moves and the cell gap is 0.33. This needs a pixel diff or the DOM. L2."),
    "page-dark": (OK, "Dark mode reads as wildly different, as it should."),
    "page-shift-1px": (OK, "A one pixel shift reads as the same, cell gap 0.51."),
    "page-mirrored": (FIXED, "Every 0.2.0 row identical. 0.3.0: cell gap 63.36. D5."),
    "page-dpr2": (f"{OK}, {FIXED}", "Refused as documented. With --allow-different-sizes each is measured natively and the warning is now in the JSON too (D10)."),
    "page-taller": (OK, "Different aspect ratios are refused with or without the flag."),
    "photo-q90": (OK, "JPEG quality 90 reads as the same."),
    "photo-q30": (f"{OK}, {LIMIT}", "Grain falls 4.43 to 3.50, which is real. Whole-frame saturation halves (19.05 to 10.46) only because the black sky's near-black pixels changed by a level or two: L4. With --isolate saturation is steady."),
    "photo-brighter": (OK, "1.12x brighter reads 1.10x on mean (highlights clip)."),
    "photo-mirrored": (FIXED, "Every 0.2.0 row identical. 0.3.0: cell gap 55.34. D5."),
    "photo-rot180": (FIXED, "Every 0.2.0 row identical. 0.3.0: cell gap 61.51. D5."),
    "gen-seeds": (OK, "Two different pictures from one recipe read as different on form, p90 and the cell gap."),
    "fm1-moved-wholeframe": (OK, "Failure mode 1 as documented: whole frame says 0.62x, --isolate says the orb is the same (1.01x)."),
    "fm1-moved-dim": (OK, "--isolate reads 0.61x for a true 0.6x on a moved, smaller orb."),
    "fm2-dim": (OK, "0.6x reads 0.60x with --isolate."),
    "fm2-trench": (OK, "The band behind the orb shows in whole-frame p10 (12.01 to 1.00) and in the histogram (21.64% below 4). --isolate swallows the band into the outline and both the sample warning and, in 0.3.0, the box warning fire."),
    "fm3-native": (f"{FIXED}, {LIMIT}", "Twice the surface noise. Whole frame cannot see it because grain is 0 (most of the frame is flat background); 0.2.0 printed ratio 0.00 and said nothing, 0.3.0 says so and points at --isolate, which reads grain 2.28 against 4.93. D6, L3."),
    "fm3-crop4x": (LIMIT, "Failure mode 3 as documented: magnified 4x the same two images read grain 0.79 against 1.00. The tool cannot know an image was upscaled. L5."),
    "samehist-shuffled": (OK, "The README demonstration: same pixels, ratio 131 against 0.02."),
    "samehist-tiles": (FIXED, "Sixteen tiles rearranged: every 0.2.0 row identical including grain, form and ratio. 0.3.0: cell gap 45.74. D5."),
    "shift-1px": (OK, "Reads as the same."),
    "resize-nearest-lanczos": (f"{FIXED}, {LIMIT}", "Nearest-neighbour downscale is visibly gritty. Whole frame: grain 0 on both, now said (D6, L3). --isolate: grain 2.50 against 11.18."),
    "resize-bilinear-lanczos": (OK, "Close whole frame; --isolate shows the small real grain difference (2.50 against 1.93)."),
    "jpeg-q90": (f"{OK}, {LIMIT}", "Whole-frame saturation 44.44 to 35.29 is the near-black ground moving by one level (L4). --isolate is steady except grain 3.00 to 2.00, which is JPEG smoothing and real."),
    "jpeg-q30": (f"{OK}, {LIMIT}", "As above; --isolate grain 3.00 to 1.00 is real smoothing."),
    "profile-same-numbers": (f"{FIXED}, {LIMIT}", "Same numbers, different profiles: 0.2.0 silent, 0.3.0 warns (D4). Nothing is converted (L6)."),
    "profile-converted": (f"{FIXED}, {LIMIT}", "Same colours on screen, different numbers: the warning now explains the small gaps (D4, L6)."),
    "profile-untagged": (OK, "An sRGB tag against no tag: no warning, all deltas 0."),
    "alpha-hidden": (FIXED, "Identical on screen; 0.2.0 read mean 220.86 against 50.31. 0.3.0 refuses, and with --background on either colour every delta is 0. D1."),
    "alpha-premultiplied": (f"{FIXED}, {LIMIT}", "0.2.0 measured hidden pixels. 0.3.0 refuses; with --background the dark fringe reads mean -2.09, cell gap 6.35. It cannot tell that a file is premultiplied (L7). D1."),
    "alpha-vs-flat-white": (FIXED, "A transparent PNG against the same thing flattened on white: 0.2.0 mean 225.20 against 50.31; 0.3.0 with --background white, all deltas 0. D1."),
    "alpha-vs-flat-black": (FIXED, "As above on black. D1."),
    "alpha-opaque": (OK, "RGBA with nothing see-through is accepted silently and reads the same as RGB."),
    "alpha-grey-la": (FIXED, "Grey plus alpha was read with alpha ignored. 0.3.0 refuses; with --background white the cell gap is 108.90. D1."),
    "palette-64": (OK, "A 64-colour palette PNG reads the same within 0.2."),
    "palette-transparent": (FIXED, "A palette PNG with a transparent index was read as opaque. 0.3.0 refuses until given a background. D1."),
    "grey8": (OK, "A greyscale copy shows in saturation (44.44 to 0) and, in 0.3.0, in the channel rows."),
    "grey16": (FIXED, "0.2.0 read a normal 16-bit PNG as mean 255.00 on every row. 0.3.0 reads it identical to the 8-bit copy. D2."),
    "rgb16": (OK, "Pillow already reduces 16-bit RGB PNGs correctly."),
    "float32": (FIXED, "0.2.0 read mean 0.00 on every row. 0.3.0 refuses and says why. D2."),
    "int32": (FIXED, "As grey16, from a 32-bit integer TIFF. D2."),
    "onebit": (OK, "A 1-bit dither reads as different on percentiles, and with --isolate on grain."),
    "cmyk": (f"{OK}, {LIMIT}", "CMYK JPEG reads the same as the RGB JPEG apart from near-black saturation (L4). No profile-based CMYK conversion is done."),
    "webp": (OK, "Lossless WebP: all deltas 0."),
    "bmp": (OK, "BMP: all deltas 0."),
    "tiff": (OK, "TIFF: all deltas 0."),
    "exif-rot6": (FIXED, "0.2.0 refused the pair for different aspect ratios. 0.3.0 turns it upright and reads it the same. D3."),
    "exif-rot3": (FIXED, "0.2.0 measured it upside down: --isolate read mean 130.17 against 126.61 for one picture. 0.3.0: 130.17 against 130.18. D3."),
    "tiny": (f"{FIXED}, {LIMIT}", "0.2.0 printed form 0.00 and ratio 0.00 for an 8 x 8 image. 0.3.0 prints - and says the sample is too small (D8). specks extrapolates 29 pixels to 453125 per megapixel (L8)."),
    "one-pixel": (FIXED, "1 x 1: no crash; form and ratio are - in 0.3.0. D8."),
    "strip": (OK, "1 x 500: no crash."),
    "size-half": (OK, "Refused as documented; measured natively with the flag."),
    "black-black": (OK, "All zeros; --isolate finds no object and stops."),
    "white-white": (f"{OK}, {FIXED}", "All 255. --isolate said only that the ground is too uneven, which is not what a white frame is; the message now also names a mostly bright frame (wording, part of D7)."),
    "black-white": (OK, "x is - where the reference is 0, deltas are right."),
    "white-black": (OK, "As above."),
    "noise-seeds": (OK, "Two fields of static read the same."),
    "noise-grey": (OK, "Static against flat grey: grain 55.66 against 0."),
    "hue-swap": (FIXED, "Red against a green of equal luma and saturation: every 0.2.0 row within 0.15. 0.3.0: red -255, green +76. D5."),
    "hdr-clipped": (OK, "A hard clip against a soft shoulder shows in every tone row."),
    "highlight-blown": (f"{OK}, {FIXED}", "Whole frame shows it in form (15.93 to 21.07) and with --isolate in p90 (162 to 255). The default histogram could not: both read 100% above 100. histogram --bins now can (2.84% above 250). D11."),
    "dark-crushed": (f"{OK}, {LIMIT}", "mean 10.38 to 4.42 and p10 9 to 2 show it; the histogram shows it best (3.05% to 86.21% below 4). dark_share reads 100% on both and --isolate finds no object in a scene this dark, which is the honest answer (L9)."),
    "gif-frames": (FIXED, "A two-frame GIF whose second frame is mirrored read as identical with no comment. 0.3.0 says only the first frame was measured. D9."),
    "bad-text": (OK, "A clear one-line error, exit 1."),
    "bad-empty": (OK, "A clear one-line error, exit 1."),
    "bad-truncated": (OK, "A clear one-line error, exit 1."),
    "bad-missing": (OK, "A clear one-line error, exit 1."),
    "bad-directory": (OK, "A clear one-line error, exit 1."),
    "large": (LIMIT, "Correct but slow: see Timings. 0.3.0 prints a note before starting and names --step. L10."),
}

WARNING_CODES = [
    ("different colour profiles", "profiles differ"),
    ("grain is 0", "grain is 0"),
    ("too few pixels", "too small for form"),
    ("too uneven", "brightness-cutoff outline"),
    ("differently shaped boxes", "box shapes differ"),
    ("frames", "first frame only"),
    ("differ in size", "sizes differ"),
]


def codes(warnings):
    found = []
    for text in warnings:
        for needle, code in WARNING_CODES:
            if needle in text and code not in found:
                found.append(code)
    return found


def stderr_codes(stderr):
    return codes([" ".join(stderr.split())])


def cell(run, stderr_run=None):
    """One table cell: what a compare --json run said."""
    if run is None:
        return "not run"
    if run["traceback"]:
        return "**traceback**"
    if run["exit"] != 0:
        message = " ".join(run["stderr"].strip().split())
        for marker, short in (("transparent pixels", "stops: transparent pixels, needs --background"),
                              ("32-bit float", "stops: 32-bit float image"),
                              ("different aspect ratios", "stops: different aspect ratios"),
                              ("different sizes", "stops: different sizes"),
                              ("no object found", "stops: no object found"),
                              ("too small to", "stops: object too small"),
                              ("cannot open", "stops: cannot open")):
            if marker in message:
                return short
        return "stops: " + message[:60]
    data = json.loads(run["stdout"])
    f = data["fields"]
    parts = [f"mean {f['mean']['reference']:.2f} / {f['mean']['candidate']:.2f}"]
    moved = []
    for name in ("p10", "p90", "saturation", "red", "green", "blue", "grain", "form", "ratio", "dark_share"):
        row = f.get(name)
        if row is None or row["delta"] is None:
            continue
        if abs(row["delta"]) > max(1.0, 0.03 * abs(row["reference"])):
            moved.append(f"{name} {row['reference']:g} / {row['candidate']:g}")
    if moved:
        parts.append("; ".join(moved[:4]) + (" ..." if len(moved) > 4 else ""))
    elif abs(f["mean"]["delta"]) <= max(1.0, 0.03 * abs(f["mean"]["reference"])):
        parts.append("all rows within 3%")
    gap = data.get("cell_gap")
    if gap is not None:
        parts.append(f"cell gap {gap['max']:.2f}")
    if data["sample_warning"]:
        parts.append("SAMPLE WARNING")
    said = codes(data["warnings"]) if "warnings" in data else stderr_codes((stderr_run or run)["stderr"])
    if said:
        parts.append("says: " + ", ".join(said))
    return ". ".join(parts)


def esc(text: str) -> str:
    return text.replace("|", "\\|")


def main() -> None:
    out: list[str] = []
    w = out.append
    cases = AFTER["cases"]
    counts = {OK: 0, FIXED: 0, LIMIT: 0}
    for c in cases:
        verdict = VERDICTS[c["id"]][0]
        for key in counts:
            if key in verdict:
                counts[key] += 1

    def total(results, pred):
        return sum(1 for c in results["cases"] for r in c["runs"].values() if pred(r))

    runs_base = total(BASE, lambda r: True) + len(BASE["extra"])
    runs_after = total(AFTER, lambda r: True) + len(AFTER["extra"])
    tb_base = total(BASE, lambda r: r["traceback"]) + sum(e["traceback"] for e in BASE["extra"])
    tb_after = total(AFTER, lambda r: r["traceback"]) + sum(e["traceback"] for e in AFTER["extra"])

    w("# pixel-truth stress report\n")
    w("Run on 7 December 2026 on a MacBook Pro (Apple M5), macOS, Pillow 13.0.0. "
      "0.2.0 was the copy installed with `uv tool` (Python 3.14.7). 0.3.0 is the working tree "
      "(Python 3.12.15). No commit was made and nothing was pushed.\n")
    w("## Verdict\n")
    w(f"The arithmetic is sound and the tool almost never crashes: on six ordinary pairs every "
      "row agreed with an independent numpy calculation to within 0.005, and there was one "
      f"traceback in {runs_base} commands (`--step 0`). Its failures were of two other kinds. It "
      "measured the wrong picture for transparent, 16-bit, float and EXIF-rotated files, "
      "each time printing a tidy table. And it called visibly different images the same "
      "whenever the difference was one of hue or of position: a mirrored page, a photograph "
      "upside down and shuffled tiles read identical on every row, and a recoloured button "
      "moved nothing by more than 0.11.\n")
    w(f"Of {len(cases)} cases: {counts[FIXED]} had a defect that is now fixed, {counts[LIMIT]} "
      f"touch a limit that is not fixed and is written down, and {counts[OK]} were right already "
      "(a case can be in more than one group, so these add up to more than the total). "
      f"Tracebacks: {tb_base} in {runs_base} commands on 0.2.0, {tb_after} in {runs_after} on 0.3.0. "
      "The test suite went from 24 tests to 45, all passing on Python 3.9 with Pillow 9.0.0, "
      "on 3.12 and on 3.13 with Pillow 13.0.0. 20 of the 21 new tests fail on 0.2.0; the other "
      "one guards behaviour that must not change (opaque RGBA is accepted).\n")

    w("## How it was run\n")
    w("- Fixtures: `fixtures/`, built by `make_fixtures.py` and `blender_render.py`. Sources and "
      "licences are in `fixtures/SOURCES.md`. 8.1 MB.\n"
      "- Runner: `run_stress.py <tool> <label>`. For every pair it runs `compare`, "
      "`compare --isolate`, `compare --json`, `compare --isolate --json`, "
      "`compare --allow-different-sizes` (with and without `--json`), `specks`, `specks --json`, "
      "`specks --allow-different-sizes`, `histogram` and `histogram --json`, one process at a "
      "time, and records exit code, stdout, stderr and wall time.\n"
      "- Raw output of every command: `results-baseline-0.2.0.json` and "
      "`results-after-0.3.0.json`. The tables below are generated from those two files by "
      "`gen_report.py`; only the verdicts and the prose are hand-written.\n"
      "- \"A person sees\" is my judgement of the pair, made by looking at the fixtures on a "
      "contact sheet before any command was run. It is one reader's eye, not a study.\n"
      "- The numpy cross-check: for `blender-dimmer`, `photo-brighter`, `page-dark`, `gen-seeds`, "
      "`noise-seeds` and `mpl-changed`, mean, p10, p50, p90, saturation, red, green, blue, grain, "
      "form and dark_share of both sides were recomputed with numpy and compared with "
      "`compare --json` from 0.3.0. Largest difference: 0.005, which is rounding to two places.\n"
      "- \"All rows within 3%\" is a mechanical flag (every row within 3% of the reference or "
      "within 1.0). It is how silent misses were found, not a threshold the tool uses.\n")

    w("## Defects fixed\n")
    w("Each has a regression test in `tests/test_stress_regressions.py`. Numbers are from the two result files.\n")
    w("| | Defect in 0.2.0 | Evidence | Now | Test |\n|---|---|---|---|---|")
    fixed_rows = [
        ("D1", "Transparent pixels were read from the colour hidden under them",
         "`alpha-hidden`: two PNGs identical on screen read mean 220.86 and 50.31",
         "Refused until `--background` is given; then every delta is 0. `to_rgb(image, background)` in the library; `measure()` raises on unflattened transparency",
         "`test_transparent_pixels_are_refused...`, `test_command_line_refuses_transparency...`, `test_palette_transparency_is_refused_too`, `test_fully_opaque_alpha_is_just_dropped`"),
        ("D2", "16-bit greyscale clipped to white; float clipped to black",
         "`grey16`, `int32`: mean 33.51 against 255.00. `float32`: 33.51 against 0.00",
         "16-bit is scaled (all deltas 0). Float is refused with a reason",
         "`test_sixteen_bit_greyscale_is_scaled_not_clipped`, `test_float_images_are_refused...`"),
        ("D3", "EXIF orientation ignored",
         "`exif-rot6`: refused for different aspect ratios. `exif-rot3`: `--isolate` mean 130.17 against 126.61",
         "Orientation applied on load; both pairs read the same",
         "`test_exif_orientation_is_obeyed`"),
        ("D4", "Colour profiles ignored without comment",
         "`profile-same-numbers`: every row identical, no warning",
         "Warning when the two profiles' primaries differ. Judged by primaries, since the NASA thumbnail's sRGB profile is named only \"c2\"",
         "`test_different_colour_profiles_are_flagged`, `test_an_srgb_profile_under_another_name_is_still_srgb`"),
        ("D5", "No row could see hue or position",
         "`hue-swap`, `page-mirrored`, `photo-mirrored`, `photo-rot180`, `samehist-tiles`, `page-button-hue`: every row within 3%, most at exactly 0",
         "`red`, `green`, `blue` rows, and the cell gap under the table (63.36, 55.34, 61.51, 45.74, 37.59 on those pairs; 0.51 for a one pixel shift)",
         "`test_a_hue_swap...`, `test_cell_gap_sees_what_moved`, `test_cell_gap_is_small_for_a_one_pixel_shift...`"),
        ("D6", "`ratio 0.00` printed when grain is 0",
         "`fm3-native`: a lit orb read ratio 0.00 under a footer saying low means noise, and twice the surface noise changed nothing",
         "`-` in the table, `null` in JSON, and a warning that says to measure the object",
         "`test_ratio_is_undefined_not_zero_when_grain_is_zero`"),
        ("D7", "`--isolate` could measure different parts of the two sides in silence",
         "`blender-dimmer`: boxes 96x102 and 94x82, mean 136.24 against 136.66 for a light at 0.6x",
         "Both boxes are printed; a warning fires when their shapes differ by more than 10%. The outline is unchanged",
         "`test_isolate_says_so_when_the_two_boxes_are_different_shapes`"),
        ("D8", "`form 0.00` and `ratio 0.00` for a sample too small to have them",
         "`tiny`, `one-pixel`, `--step 5000`",
         "`-` and a warning",
         "`test_form_is_not_reported_for_an_image_too_small_to_have_one`"),
        ("D9", "Only the first frame of an animated file was measured, silently",
         "`gif-frames`: all rows equal",
         "A warning",
         "`test_only_the_first_frame_is_measured_and_it_says_so`"),
        ("D10", "`--json` dropped every warning",
         "`page-dpr2` with `--allow-different-sizes --json`: the JSON had no trace of \"not comparable\"",
         "A `warnings` list in the JSON of `compare` and `specks`",
         "`test_json_output_carries_the_warnings`"),
        ("D11", "The histogram could not see highlights",
         "`highlight-blown`: both images 100% in `>100`",
         "`histogram --bins`: 0.00% against 2.84% above 250",
         "`test_histogram_bins_can_be_chosen_for_highlights`"),
        ("D12", "`--step 0` was a traceback; `--step -1` printed a table of zeros and exited 0",
         "Argument table below",
         "Both are usage errors (exit 2); `measure(step=0)` raises `ValueError`",
         "`test_step_must_be_a_positive_whole_number`"),
        ("D13", "`specks` printed a count as a ratio",
         "`page-self`: `spread 29583.00x` because one column was empty",
         "`-` in the table, a warning, and `empty_columns` in the result. The stored `spread` value is unchanged",
         "`test_specks_flags_an_empty_column...`"),
        ("D14", "Version numbers disagreed and there was no `--version`",
         "`pixeltruth.__version__` was 0.1.0 in package 0.2.0",
         "One number, checked by a test; `pixel-truth --version`",
         "`test_version_is_one_number_everywhere`"),
    ]
    for row in fixed_rows:
        w("| " + " | ".join(esc(x) for x in row) + " |")
    w("")

    w("## Known limits (not fixed)\n")
    limits = [
        ("L1", "`--isolate` on a real render with an uneven ground can outline different things on the two sides. 0.3.0 detects the commonest sign (box shapes differ) and says so; it does not draw a better outline. When warned, crop both images by hand. The command line has no crop option, so that needs another tool."),
        ("L2", "Small content changes are invisible: `page-text` (reworded headline) cell gap 0.33, `mpl-changed` (recoloured, rescaled chart line) cell gap 3.63, every row within 3%. Use a pixel diff, the DOM, or your eyes."),
        ("L3", "Whole-frame `grain` is a median and reads 0 on any frame that is mostly flat, so whole-frame texture comparisons of an object on a plain ground see nothing (`fm3-native`, `resize-nearest-lanczos`). 0.3.0 says so each time. Measure the object."),
        ("L4", "Whole-frame `saturation` is a median too, and on a near-black ground it is the saturation of near-black pixels, which swings on a one-level change: 44.44 to 35.29 for a quality 90 JPEG of the orb, 19.05 to 10.46 for the photograph at quality 30. Those pairs look the same. With `--isolate` it is steady (37.99 to 38.07)."),
        ("L5", "The tool cannot tell that an image was upscaled (failure mode 3). `fm3-crop4x` reads grain 0.79 against 1.00 where the native pair reads 2.28 against 4.93."),
        ("L6", "No colour management. Profiles that differ are named in a warning; nothing is converted. A properly converted P3 copy reads slightly different numbers (cell gap 4.06) for the same colours on screen. Tone curves are not compared, only primaries."),
        ("L7", "A PNG holding premultiplied colour cannot be told from a straight one. It is flattened as straight, which is also how viewers show it (dark fringe: mean -2.09, cell gap 6.35)."),
        ("L8", "`specks` counts any small bright feature against a local median, so on a page it counts text edges (15350 per megapixel on `page_ref.png`), and on an 8 x 8 image it extrapolates 29 pixels to 453125 per megapixel. It is for particle fields on a dark ground."),
        ("L9", "`--isolate` looks for a bright object on a darker ground. On a light page it falls back to a brightness cutoff and says so; on a scene darker than luma 45 it finds nothing and stops. `dark_share` cannot see a change that stays below its threshold (100% against 100% on `dark-crushed`); the histogram can."),
        ("L10", "Speed. Plain Python, one pixel at a time. 6000 x 4000: see Timings. `--step 4` is the way out, and 0.3.0 says so before it starts."),
        ("L11", "`histogram --json` has no `warnings` list (its JSON is the bands themselves); its warnings go to stderr only. The library does not read EXIF or profiles; only the command line does."),
        ("L12", "Garbage in is not checked for `--above` and `--dark-below`: `specks --above -5` reports 1000000 per megapixel in every column."),
    ]
    for code, text in limits:
        w(f"- **{code}.** {text}")
    w("")

    w("## Every case\n")
    w("Each cell is `compare --json` on the pair: mean reference / candidate, the rows that moved "
      "by more than 3%, the cell gap (0.3.0 only) and what the tool said. The last column of "
      "results is `compare --isolate --json` on 0.3.0.\n")
    w("| Case | Reference, candidate | A person sees | 0.2.0 | 0.3.0 | 0.3.0 `--isolate` | Verdict |\n|---|---|---|---|---|---|---|")
    for c in cases:
        if c["id"] == "large":
            continue
        b = BASE_CASES[c["id"]]
        verdict, why = VERDICTS[c["id"]]
        w("| " + " | ".join(esc(x) for x in (
            f"`{c['id']}`",
            f"`{c['reference']}`, `{c['candidate']}`. {c['note']}",
            c["person"],
            cell(b["runs"]["compare --json"]),
            cell(c["runs"]["compare --json"]),
            cell(c["runs"]["compare --isolate --json"]),
            f"**{verdict}.** {why}",
        )) + " |")
    large = cases[-1]
    assert large["id"] == "large"
    w(f"| `large` | `{large['reference']}`, `{large['candidate']}`. {large['note']} | {large['person']} | "
      f"see Timings | see Timings | see Timings | **{VERDICTS['large'][0]}.** {VERDICTS['large'][1]} |")
    w("")

    w("## Every command: exit codes\n")
    w("Over the 74 pairs. \"Stops\" is a deliberate refusal with a one-line reason (exit 1 or 2).\n")
    w("| Command | 0.2.0 ran / stopped / traceback | 0.3.0 ran / stopped / traceback |\n|---|---|---|")
    for variant in AFTER["cases"][0]["runs"]:
        def tally(results):
            ran = stopped = tb = 0
            for c in results["cases"]:
                r = c["runs"].get(variant)
                if r is None or c["id"] == "large":
                    continue
                if r["traceback"]:
                    tb += 1
                elif r["exit"] == 0:
                    ran += 1
                else:
                    stopped += 1
            return f"{ran} / {stopped} / {tb}"
        w(f"| `{variant}` | {tally(BASE)} | {tally(AFTER)} |")
    w("")

    w("## Argument handling and one-off commands\n")
    w("| Command | 0.2.0 | 0.3.0 |\n|---|---|---|")
    base_extra = {e["id"]: e for e in BASE["extra"]}

    def brief(e):
        if e is None:
            return "not run (option did not exist)"
        if e["traceback"]:
            return "**traceback**: " + e["stderr"].strip().splitlines()[-1]
        text = e["stdout"].strip()
        if e["exit"] != 0:
            return f"exit {e['exit']}: " + " ".join(e["stderr"].strip().split())[-150:]
        if text.startswith("{"):
            data = json.loads(text)
            if "fields" in data:
                gap = data.get("cell_gap")
                return (f"exit 0: n {data['reference_n']} / {data['candidate_n']}, mean "
                        f"{data['fields']['mean']['reference']} / {data['fields']['mean']['candidate']}"
                        + (f", cell gap {gap['max']}" if gap else ""))
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if lines and lines[0].startswith("share of EVERY"):
            bands = [" ".join(ln.replace("#", "").split()) for ln in lines[1:]]
            return "exit 0: " + ", ".join(b for b in bands if not b.endswith(" 0.00%"))
        if lines and lines[0].startswith("reference n="):
            mean = next((ln for ln in lines if ln.startswith("mean")), "")
            return f"exit 0: {lines[0]}; {' '.join(mean.split())}"
        if lines and lines[0].startswith("left"):
            return "exit 0: " + "; ".join(" ".join(ln.split()) for ln in lines[1:3])
        return f"exit {e['exit']}: " + (lines[0] if lines else "")

    for e in AFTER["extra"]:
        w(f"| `pixel-truth {' '.join(e['argv'])}` | {esc(brief(base_extra.get(e['id'])))} | {esc(brief(e))} |")
    w("")

    w("## Timings\n")
    w("Wall time per command, one process at a time, including Python start-up. Another "
      "workflow was using this Mac during both runs, and the two versions ran on different "
      "Python versions, so compare the two columns loosely. Seconds.\n")
    w("| Command | 0.2.0 median | 0.2.0 slowest | 0.3.0 median | 0.3.0 slowest |\n|---|---|---|---|---|")
    for variant in AFTER["cases"][0]["runs"]:
        def times(results):
            return [c["runs"][variant]["seconds"] for c in results["cases"]
                    if c["id"] != "large" and variant in c["runs"]]
        tb_, ta_ = times(BASE), times(AFTER)
        w(f"| `{variant}` | {statistics.median(tb_):.2f} | {max(tb_):.2f} | "
          f"{statistics.median(ta_):.2f} | {max(ta_):.2f} |")
    w("")
    slow_after = sorted(((r["seconds"], c["id"], name) for c in AFTER["cases"] if c["id"] != "large"
                         for name, r in c["runs"].items()), reverse=True)[:3]
    w("Slowest three among the 74 pairs on 0.3.0: "
      + "; ".join(f"`{cid}` `{name}` {sec:.2f} s" for sec, cid, name in slow_after)
      + ". The two slowest are the 800 x 600 page against its 1600 x 1200 copy, the largest pair in the set.\n")
    w("The 6000 x 4000 pair (24 megapixels each):\n")
    w("| Command | 0.2.0, Python 3.14 | 0.3.0, Python 3.12 |\n|---|---|---|")
    for variant, r in large["runs"].items():
        w(f"| `{variant}` | {BASE_CASES['large']['runs'][variant]['seconds']:.2f} | {r['seconds']:.2f} |")
    w("")
    w("The gap between those two columns is mostly the Python version or the machine's load, not the "
      "code: 0.2.0's code run once more under Python 3.12 took 34.24 s for the same `compare` "
      "(`time python -m pixeltruth.cli compare ...` on a copy of the installed package). "
      "0.3.0 does slightly more work per pixel (three channel sums and the cell gap).\n")
    w("A profile of `measure()` on a 1500 x 1000 image (cProfile) put about a third of the time in "
      "`statistics.mean`, which adds exactly using fractions. Replacing it would change results in "
      "the last decimal places, so it was left alone.\n")

    w("## What was not tested\n")
    w("- Real output from an image generator (no image model was called; `gen_seed*.png` are procedural stand-ins).\n"
      "- Real browser screenshots (the pages are drawn with Pillow, so there is no subpixel text rendering or real antialiasing).\n"
      "- Apple's own Display P3 profile (a hand-built matrix profile with the P3 primaries was used).\n"
      "- HEIC, AVIF, EXR and RAW files, CMYK with an embedded profile, and animated WebP or APNG.\n"
      "- Windows and Linux. Python 3.10, 3.11 and 3.14 were not run against 0.3.0 (3.9, 3.12 and 3.13 were).\n"
      "- Images larger than 24 megapixels, and memory use.\n")

    (HERE / "STRESS-REPORT.md").write_text("\n".join(out) + "\n")
    print("wrote STRESS-REPORT.md", counts, runs_base, runs_after, tb_base, tb_after)


if __name__ == "__main__":
    main()
