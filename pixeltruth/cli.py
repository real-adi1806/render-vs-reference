"""Command line entry point.

    pixel-truth compare ref.png ours.png
    pixel-truth compare ref.png ours.png --isolate
    pixel-truth histogram ours.png
    pixel-truth specks ref.png ours.png
"""

from __future__ import annotations

import argparse
import io
import json
import math
import sys
import textwrap

from PIL import Image, ImageColor, ImageOps

from . import __version__
from .core import _outline, compare, histogram, core_box, speck_density, to_rgb

try:  # Pillow can be built without littleCMS; profile names are then unknown.
    from PIL import ImageCms
except ImportError:  # pragma: no cover
    ImageCms = None


class _Notes:
    """Everything the user must know before trusting a number.

    Each note goes to stderr as it happens and is kept, so `--json` output
    carries the same words in its `warnings` list. A script that reads only
    stdout used to lose every one of them.
    """

    def __init__(self) -> None:
        self.items: list[str] = []

    def add(self, message: str) -> None:
        self.items.append(" ".join(message.split()))
        lines = [part for line in message.split("\n") for part in textwrap.wrap(line, 92)]
        print("  ! " + lines[0], file=sys.stderr)
        for line in lines[1:]:
            print("    " + line, file=sys.stderr)


# sRGB's red, green and blue as XYZ adapted to D50, which is how a profile stores them.
_SRGB_PRIMARIES = ((0.4361, 0.2225, 0.0139), (0.3851, 0.7169, 0.0971), (0.1431, 0.0606, 0.7141))
_PRIMARY_TOLERANCE = 0.005


class _Profile:
    """An embedded colour profile: its name, and its primaries when they can be read."""

    def __init__(self, data: bytes) -> None:
        self.data = data
        self.name = "an unnamed profile"
        self.primaries = None
        if ImageCms is None:
            return
        try:
            profile = ImageCms.ImageCmsProfile(io.BytesIO(data))
            name = (ImageCms.getProfileDescription(profile) or "").strip()
            if name:
                self.name = name
            inner = profile.profile
            self.primaries = tuple(tuple(getattr(inner, key)[0])
                                   for key in ("red_colorant", "green_colorant", "blue_colorant"))
        except Exception:
            pass


def _profile(img: Image.Image):
    data = img.info.get("icc_profile")
    return _Profile(data) if data else None


def _same_colour_space(a, b) -> bool:
    """Whether two profiles (None means no profile) describe the same colours.

    Judged by the primaries, not the name: Wikimedia's thumbnails carry a
    compact sRGB profile whose whole name is "c2", and a name match called that
    a different colour space from sRGB. No profile is read as sRGB, which is
    what browsers and most viewers do. Tone curves are not compared.
    """
    if a is None and b is None:
        return True
    if a is not None and b is not None and a.data == b.data:
        return True
    pa = _SRGB_PRIMARIES if a is None else a.primaries
    pb = _SRGB_PRIMARIES if b is None else b.primaries
    if pa is None or pb is None:
        return False
    return all(abs(x - y) <= _PRIMARY_TOLERANCE for ca, cb in zip(pa, pb) for x, y in zip(ca, cb))


def _load(path: str, background, notes: _Notes):
    """Open a file as the RGB picture a viewer would show. Returns (image, profile or None)."""
    try:
        img = Image.open(path)
        frames = getattr(img, "n_frames", 1)
        profile = _profile(img)
        # A phone photo is usually stored sideways with a note saying "rotate me".
        # Viewers obey the note; measuring the stored pixels measured it sideways.
        img = ImageOps.exif_transpose(img)
        img.load()
    except Exception as exc:
        raise SystemExit(f"cannot open {path}: {exc}")
    if frames > 1:
        notes.add(f"{path} has {frames} frames. Only the first was measured.")
    try:
        return to_rgb(img, background), profile
    except ValueError as exc:
        hint = ""
        if "transparent" in str(exc):
            hint = (" with --background, for example --background white or "
                    "--background \"#0b0c12\". Both images are flattened onto it")
        raise SystemExit(f"{path}: {exc}{hint}.")


def _check_profiles(ref_profile, cand_profile, notes: _Notes) -> None:
    if _same_colour_space(ref_profile, cand_profile):
        return
    notes.add(
        "the two files carry different colour profiles "
        f"(reference: {ref_profile.name if ref_profile else 'none, read as sRGB'}; "
        f"candidate: {cand_profile.name if cand_profile else 'none, read as sRGB'}).\n"
        "The stored numbers were measured as they are, with no colour management. Equal\n"
        "numbers here are not equal colours on a screen, and unequal numbers may be the\n"
        "same colours. Convert both files to sRGB first, then compare.")


def _check_single_profile(profile, path: str, notes: _Notes) -> None:
    if not _same_colour_space(profile, None):
        notes.add(f"{path} carries the colour profile \"{profile.name}\". Its stored numbers were "
                  "measured as they are,\nwith no colour management.")


LARGE_PIXELS = 8_000_000


def _hint_if_large(img: Image.Image, step: int) -> None:
    """Say so before a long silence. Not a warning about the numbers, so stderr only."""
    if img.width * img.height // (step * step) > LARGE_PIXELS:
        print(f"  ({img.width}x{img.height} is {img.width * img.height / 1e6:.0f} megapixels, "
              "measured one pixel at a time: this can take a minute.\n"
              "   --step 4 measures every 4th pixel each way, the same on both sides, and is "
              "far quicker.)", file=sys.stderr)


def _prepare(img: Image.Image, use_isolate: bool, label: str, notes: _Notes):
    """Optionally reduce an image to the core of its main object. Returns (image, box or None)."""
    if not use_isolate:
        return img, None
    mask, from_ground = _outline(img)
    if mask is None:
        raise SystemExit(f"{label}: no object found, so nothing was measured "
                         "(measuring the whole frame would measure the background)")
    if not from_ground:
        notes.add(f"{label}: the ground is too uneven to outline the object against, so it was\n"
                  "outlined with a brightness cutoff. A brighter or darker copy would be measured\n"
                  "over a different region: if brightness differs, crop both sides by hand.\n"
                  "(This also happens when more than half the frame is bright, as on a light page:\n"
                  "--isolate looks for a bright object on a darker ground.)")
    box = core_box(mask)
    bw, bh = box[2] - box[0], box[3] - box[1]
    if bw < 20 or bh < 20:
        raise SystemExit(f"{label}: object found, but its core ({bw}x{bh} px) is too small to "
                         "measure, so nothing was measured (measuring the whole frame would "
                         "mostly measure the background)")
    return img.crop(box), box


ASPECT_TOLERANCE = 0.01   # relative difference in width/height still treated as one shape
BOX_SHAPE_TOLERANCE = 0.10   # how far two isolated boxes may differ in shape before it is said


def _check_boxes(ref_box, cand_box, notes: _Notes) -> None:
    """Say so when --isolate drew differently shaped boxes on the two sides.

    The same object, moved or scaled, keeps its shape. On a Blender render of a
    ball on a lit floor, a patch of floor joined the outline on one side only:
    the box was 96x102 on one side and 94x82 on the other, a different part of
    the ball was measured, and a sun at 0.6x strength read mean 136.24 against
    136.66, a match. That is failure mode 1 inside the tool built against it.
    """
    rw, rh = ref_box[2] - ref_box[0], ref_box[3] - ref_box[1]
    cw, ch = cand_box[2] - cand_box[0], cand_box[3] - cand_box[1]
    ra, ca = rw / rh, cw / ch
    if abs(ra - ca) > BOX_SHAPE_TOLERANCE * max(ra, ca):
        notes.add(
            f"--isolate measured differently shaped boxes on the two sides ({rw}x{rh} px and "
            f"{cw}x{ch} px).\n"
            "The same object keeps its shape when it moves or scales, so the two outlines\n"
            "probably do not cover the same thing and the rows below compare different parts.\n"
            "Crop both images to the object by hand, by the same rule, and compare the crops.")


def _require_comparable(a: Image.Image, b: Image.Image, allow_different_sizes: bool,
                        notes: _Notes) -> None:
    """Stop unless the two images can be compared without resampling either.

    The old behaviour squeezed both images to the smaller one's size. Grain is a
    neighbour statistic, so that averaged the noise away on the larger side (the
    same renderer read 6.00 at 400 px and 2.00 at 800 px) and, when the shapes
    differed, bent one image to fit. That is failure mode 3, so nothing is
    resampled any more: each image is measured at its own native resolution.
    """
    if a.size == b.size:
        return
    ratio_a, ratio_b = a.width / a.height, b.width / b.height
    if abs(ratio_a - ratio_b) > ASPECT_TOLERANCE * max(ratio_a, ratio_b):
        raise SystemExit(
            f"the images have different aspect ratios ({a.width}x{a.height} and "
            f"{b.width}x{b.height}), so nothing was measured. Making them the same "
            "size would stretch one of them. Crop both to the same shape by the same rule, "
            "at their native resolution.")
    if not allow_different_sizes:
        raise SystemExit(
            f"the images have different sizes ({a.width}x{a.height} and {b.width}x{b.height}), "
            "so nothing was measured. Grain and the form/grain ratio are neighbour "
            "statistics and are not comparable between sizes, and resizing first would "
            "change them. Render or crop both to one size. To measure each at its own "
            "native resolution anyway, pass --allow-different-sizes.")
    notes.add(f"the images differ in size ({a.width}x{a.height} and {b.width}x{b.height}). "
              "Each was measured at its native resolution,\n"
              "so grain and ratio are not comparable between the two sides; read only "
              "mean, percentiles,\n"
              "colour channels, saturation and dark_share.")


def _cell(value) -> str:
    return f"{value:>10.2f}" if value is not None else f"{'-':>10}"


def cmd_compare(args) -> int:
    notes = _Notes()
    ref, ref_profile = _load(args.reference, args.background, notes)
    cand, cand_profile = _load(args.candidate, args.background, notes)
    _check_profiles(ref_profile, cand_profile, notes)
    # Checked on the files as loaded, before --isolate crops them: the crops differ in
    # size whenever the objects do, which says nothing about the pixel grids.
    _require_comparable(ref, cand, args.allow_different_sizes, notes)
    _hint_if_large(ref, args.step)
    ref, ref_box = _prepare(ref, args.isolate, "reference", notes)
    cand, cand_box = _prepare(cand, args.isolate, "candidate", notes)
    if args.isolate:
        _check_boxes(ref_box, cand_box, notes)

    result = compare(ref, cand, step=args.step, dark_below=args.dark_below)
    for message in result["warnings"]:
        notes.add(message)
    result["warnings"] = notes.items
    if args.isolate:
        result["isolate"] = {"reference_box": list(ref_box), "candidate_box": list(cand_box)}

    if args.json:
        print(json.dumps(result, indent=2))
        return 0

    print(f"  reference n={result['reference_n']}   candidate n={result['candidate_n']}")
    if args.isolate:
        print(f"  measured boxes (left, top, right, bottom): reference {tuple(ref_box)}   "
              f"candidate {tuple(cand_box)}")
    if result["sample_warning"]:
        print("  ! SAMPLE SIZES DIFFER BY MORE THAN 25%.")
        print("    The two sides are not the same population; treat every row below")
        print("    as suspect. See docs/FAILURE-MODES.md #2.")
    print()
    print(f"  {'field':<12} {'reference':>10} {'candidate':>10} {'delta':>9} {'x':>7}")
    print("  " + "-" * 52)
    for name, row in result["fields"].items():
        x = f"{row['x']:.2f}" if row["x"] is not None else "-"
        delta = f"{row['delta']:>+9.2f}" if row["delta"] is not None else f"{'-':>9}"
        print(f"  {name:<12} {_cell(row['reference'])} {_cell(row['candidate'])} {delta} {x:>7}")
    print()
    gap = result["cell_gap"]
    if gap is not None:
        where = f" ({gap['channel']}, column {gap['column']}, row {gap['row']})" if gap["max"] else ""
        print(f"  largest gap between matching cells of a 4x4 grid: {gap['max']:.2f} levels{where}")
        print("  the rows above describe each image as a whole; this one is about where things are.")
    print("  ratio is form/grain: a lit solid is well above 1, noise on a shape is below.")
    return 0


def cmd_histogram(args) -> int:
    notes = _Notes()
    img, profile = _load(args.image, args.background, notes)
    _check_single_profile(profile, args.image, notes)
    try:
        out = histogram(img, bins=args.bins) if args.bins else histogram(img)
    except ValueError as exc:
        raise SystemExit(f"--bins: {exc}")
    if args.json:
        print(json.dumps(out, indent=2))
        return 0
    print("  share of EVERY pixel, no mask, no threshold (luma, 0-255):")
    for band, pct in out.items():
        bar = "#" * int(pct / 2)
        print(f"  {band:>8}  {pct:5.2f}%  {bar}")
    return 0


def cmd_specks(args) -> int:
    notes = _Notes()
    ref, ref_profile = _load(args.reference, args.background, notes)
    cand, cand_profile = _load(args.candidate, args.background, notes)
    _check_profiles(ref_profile, cand_profile, notes)
    _require_comparable(ref, cand, args.allow_different_sizes, notes)
    a = speck_density(ref, above=args.above)
    b = speck_density(cand, above=args.above)
    if any(r["empty_columns"] and r["total_per_mpx"] for r in (a, b)):
        notes.add("at least one column has no specks at all. spread is then the fullest column "
                  "over 1,\nwhich is a count and not a ratio: read the columns, not the spread.")
    if args.json:
        print(json.dumps({"reference": a, "candidate": b, "warnings": notes.items}, indent=2))
        return 0
    print(f"  {'':<12} {'left':>9} {'c-left':>9} {'c-right':>9} {'right':>9} {'total':>9} {'spread':>8}")
    for label, r in (("reference", a), ("candidate", b)):
        cols = "".join(f"{v:>10d}" for v in r["columns"])
        spread = f"{r['spread']:>8.2f}x" if not r["empty_columns"] else f"{'-':>9}"
        print(f"  {label:<12}{cols} {r['total_per_mpx']:>9d} {spread}")
    print()
    print("  per megapixel, local-median detector. spread is max/min across columns:")
    print("  a field that is even has a low spread; one stuck to one side does not.")
    return 0


def _positive_int(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a whole number")
    if value < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return value


def _colour(text: str):
    try:
        return ImageColor.getrgb(text)[:3]
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"{text!r} is not a colour. Use a name (white, black) or hex (#0b0c12)")


def _bins(text: str):
    message = "give increasing numbers separated by commas, such as 64,128,192,250"
    try:
        values = [float(part) for part in text.split(",")]
    except ValueError:
        raise argparse.ArgumentTypeError(message)
    if not all(math.isfinite(v) for v in values):
        raise argparse.ArgumentTypeError(message)
    return values


BACKGROUND_HELP = ("the colour an image with transparent pixels is shown on, as a name or hex "
                   "(white, \"#0b0c12\"). Needed only when a file has see-through pixels; "
                   "without it such a file is refused")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="pixel-truth",
        description="Measure a render against a reference without lying to yourself.",
    )
    parser.add_argument("--version", action="version", version=f"pixel-truth {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    c = sub.add_parser("compare", help="run one instrument over both images")
    c.add_argument("reference")
    c.add_argument("candidate")
    c.add_argument("--isolate", action="store_true",
                   help="reduce each side to the core of its largest bright object")
    c.add_argument("--step", type=_positive_int, default=1,
                   help="sample every Nth pixel (same on both sides)")
    c.add_argument("--dark-below", type=float, default=30.0)
    c.add_argument("--allow-different-sizes", action="store_true",
                   help="measure images of different sizes at native resolution anyway "
                        "(grain and ratio are then not comparable)")
    c.add_argument("--background", type=_colour, default=None, help=BACKGROUND_HELP)
    c.add_argument("--json", action="store_true")
    c.set_defaults(func=cmd_compare)

    h = sub.add_parser("histogram", help="unmasked luma histogram of every pixel")
    h.add_argument("image")
    h.add_argument("--bins", type=_bins, default=None,
                   help="band edges in luma, increasing and comma separated. The default "
                        "(4,10,15,20,30,50,100) is for dark scenes; for highlights try "
                        "64,128,192,235,250")
    h.add_argument("--background", type=_colour, default=None, help=BACKGROUND_HELP)
    h.add_argument("--json", action="store_true")
    h.set_defaults(func=cmd_histogram)

    s = sub.add_parser("specks", help="small-feature density in vertical columns")
    s.add_argument("reference")
    s.add_argument("candidate")
    s.add_argument("--above", type=float, default=12.0)
    s.add_argument("--allow-different-sizes", action="store_true",
                   help="measure images of different sizes at native resolution anyway "
                        "(densities are per megapixel of each image)")
    s.add_argument("--background", type=_colour, default=None, help=BACKGROUND_HELP)
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_specks)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
