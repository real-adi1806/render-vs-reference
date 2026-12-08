"""Regression tests from the 0.3.0 stress run.

Each test rebuilds one situation in which 0.2.0 crashed, measured the wrong
picture, or called two visibly different images the same, and asserts the
answer it gives now. The run itself, with every case and its numbers, is in
evals/stress/STRESS-REPORT.md.
"""

import json
import re
import sys
from array import array
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

import pixeltruth
from pixeltruth.core import cell_gap, compare, histogram, measure, speck_density, to_rgb

from test_core import _orb, _run_cli


def _disc_rgba(hidden):
    """An orange disc with a soft edge on a transparent ground.

    `hidden` is the colour stored under the fully transparent pixels, which no
    viewer ever shows.
    """
    im = Image.new("RGBA", (120, 90), hidden + (0,))
    px = im.load()
    for y in range(90):
        for x in range(120):
            d = ((x - 60) ** 2 + (y - 45) ** 2) ** 0.5
            alpha = max(0.0, min(1.0, (30 - d) / 6))
            if alpha > 0:
                px[x, y] = (230, 140, 40, int(round(alpha * 255)))
    return im


def _page(mirrored=False, button=(37, 99, 235)):
    """A light page with a dark bar on the left and one coloured button."""
    im = Image.new("RGB", (240, 160), (250, 250, 248))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 50, 159], fill=(24, 26, 32))
    d.rectangle([80, 100, 140, 124], fill=button)
    return im.transpose(Image.FLIP_LEFT_RIGHT) if mirrored else im


# ── the picture measured must be the picture shown ───────────────────────────

def test_transparent_pixels_are_refused_rather_than_read_from_what_is_hidden():
    """Two files that look identical read mean 220.86 and 50.31 in 0.2.0.

    The only difference is the colour stored under the fully transparent
    pixels, which Pillow's convert("RGB") exposes and no viewer shows.
    """
    white_under, black_under = _disc_rgba((255, 255, 255)), _disc_rgba((0, 0, 0))
    for im in (white_under, black_under):
        with pytest.raises(ValueError, match="transparent"):
            measure(im)
        with pytest.raises(ValueError, match="transparent"):
            histogram(im)
        with pytest.raises(ValueError, match="transparent"):
            speck_density(im)

    for background in ((255, 255, 255), (0, 0, 0), (11, 12, 18)):
        a = measure(to_rgb(white_under, background))
        b = measure(to_rgb(black_under, background))
        assert a == b, background

    # and the background really is what shows through
    on_white = measure(to_rgb(white_under, (255, 255, 255)))
    on_black = measure(to_rgb(white_under, (0, 0, 0)))
    assert on_white.mean > 200 and on_black.mean < 60


def test_command_line_refuses_transparency_until_told_the_background(tmp_path, capsys):
    a, b = tmp_path / "a.png", tmp_path / "b.png"
    _disc_rgba((255, 255, 255)).save(a)
    _disc_rgba((0, 0, 0)).save(b)

    for argv in (["compare", str(a), str(b)], ["specks", str(a), str(b)], ["histogram", str(a)]):
        code, out, _ = _run_cli(argv, capsys)
        assert "transparent pixels" in str(code) and "--background" in str(code), argv
        assert out == "", argv

    code, out, _ = _run_cli(["compare", str(a), str(b), "--background", "white", "--json"], capsys)
    assert code == 0
    fields = json.loads(out)["fields"]
    assert all(row["delta"] in (0, None) for row in fields.values()), fields
    assert json.loads(out)["cell_gap"]["max"] == 0

    code, _, _ = _run_cli(["compare", str(a), str(b), "--background", "not-a-colour"], capsys)
    assert code == 2


def test_fully_opaque_alpha_is_just_dropped(tmp_path, capsys):
    """Most screenshots are RGBA with nothing see-through. They must still work."""
    rgb = _orb((120, 90), 60, 1.0)
    assert measure(rgb.convert("RGBA")) == measure(rgb)
    path_rgb, path_rgba = tmp_path / "rgb.png", tmp_path / "rgba.png"
    rgb.save(path_rgb)
    rgb.convert("RGBA").save(path_rgba)
    code, _, err = _run_cli(["compare", str(path_rgb), str(path_rgba)], capsys)
    assert code == 0 and "transparent" not in err


def test_palette_transparency_is_refused_too(tmp_path):
    path = tmp_path / "p.png"
    _orb((120, 90), 60, 1.0).convert("P", palette=Image.ADAPTIVE, colors=32).save(path, transparency=0)
    with pytest.raises(ValueError, match="transparent"):
        measure(Image.open(path))


def test_sixteen_bit_greyscale_is_scaled_not_clipped(tmp_path):
    """convert("RGB") clips a 16-bit image, so 0.2.0 read a normal picture as mean 255.0."""
    grey = _orb((120, 90), 60, 1.0).convert("L")
    wide = grey.convert("I").point(lambda v: v * 257)
    path = tmp_path / "grey16.png"
    # Built from raw bytes: Pillow 9.0's own I to I;16 conversion clips at 32767.
    raw = array("H", [v * 257 for v in grey.tobytes()])
    if sys.byteorder == "big":
        raw.byteswap()
    Image.frombytes("I;16", grey.size, raw.tobytes()).save(path)
    opened = Image.open(path)
    assert opened.getextrema()[1] > 255, "the fixture must really hold 16-bit values"
    assert measure(opened) == measure(grey)
    assert measure(wide) == measure(grey)                  # the same values in a 32-bit image
    assert histogram(opened) == histogram(grey)


def test_float_images_are_refused_rather_than_read_as_black():
    """A 0.0 to 1.0 float image clipped to all black and read mean 0.0 in 0.2.0."""
    as_float = _orb((120, 90), 60, 1.0).convert("L").convert("F").point(lambda v: v * (1 / 255))
    with pytest.raises(ValueError, match="float"):
        measure(as_float)


def test_exif_orientation_is_obeyed(tmp_path, capsys):
    """A file stored sideways with "rotate me" in its EXIF is shown upright.

    0.2.0 measured the stored pixels: it refused this pair for "different
    aspect ratios", and for an upside-down file it measured the wrong end.
    """
    upright = _orb((90, 70), 50, 1.0)
    path_up, path_side, path_down = tmp_path / "up.png", tmp_path / "side.png", tmp_path / "down.png"
    upright.save(path_up)
    for path, stored, orientation in ((path_side, upright.transpose(Image.ROTATE_90), 6),
                                      (path_down, upright.transpose(Image.ROTATE_180), 3)):
        exif = Image.Exif()
        exif[0x0112] = orientation
        stored.save(path, exif=exif)

    for path in (path_side, path_down):
        code, out, _ = _run_cli(["compare", str(path_up), str(path), "--json"], capsys)
        assert code == 0, code
        result = json.loads(out)
        assert result["cell_gap"]["max"] == 0, path
        assert all(row["delta"] in (0, None) for row in result["fields"].values()), path


def test_only_the_first_frame_is_measured_and_it_says_so(tmp_path, capsys):
    still, gif = tmp_path / "still.png", tmp_path / "two.gif"
    frame = _orb((120, 90), 60, 1.0)
    frame.save(still)
    frame.save(gif, save_all=True, append_images=[frame.transpose(Image.FLIP_LEFT_RIGHT)], duration=100)
    code, out, err = _run_cli(["compare", str(still), str(gif), "--json"], capsys)
    assert code == 0
    assert "2 frames" in err
    assert any("2 frames" in w for w in json.loads(out)["warnings"])


def test_different_colour_profiles_are_flagged(tmp_path, capsys):
    """The same numbers under two profiles are two different colours on screen.

    0.2.0 ignored the profile and reported every row identical with no warning.
    """
    ImageCms = pytest.importorskip("PIL.ImageCms")
    srgb = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    other = ImageCms.ImageCmsProfile(ImageCms.createProfile("LAB")).tobytes()
    plain, tagged_srgb, tagged_other = (tmp_path / n for n in ("plain.png", "srgb.png", "other.png"))
    _page().save(plain)
    _page().save(tagged_srgb, icc_profile=srgb)
    _page().save(tagged_other, icc_profile=other)

    code, out, err = _run_cli(["compare", str(tagged_srgb), str(tagged_other), "--json"], capsys)
    assert code == 0
    assert "different colour profiles" in err
    assert any("different colour profiles" in w for w in json.loads(out)["warnings"])

    # sRGB against no profile is the same thing to a viewer: nothing to say.
    code, out, err = _run_cli(["compare", str(tagged_srgb), str(plain), "--json"], capsys)
    assert code == 0
    assert "colour profiles" not in err


# ── differences every 0.2.0 row was blind to ─────────────────────────────────

def test_a_hue_swap_at_equal_brightness_shows_in_the_channel_rows():
    """Pure red against a green of the same luma and saturation: 0.2.0 read every row equal."""
    red = Image.new("RGB", (120, 90), (255, 0, 0))
    green = Image.new("RGB", (120, 90), (0, 76, 0))
    fields = compare(red, green)["fields"]
    assert abs(fields["mean"]["delta"]) < 1 and fields["saturation"]["delta"] == 0
    assert fields["red"]["delta"] == -255
    assert fields["green"]["delta"] == 76


def test_cell_gap_sees_what_moved(tmp_path):
    """A mirrored page has the same pixels, so every whole-image row is identical."""
    page, mirrored = _page(), _page(mirrored=True)
    result = compare(page, mirrored)
    assert all(row["delta"] in (0, None) for row in result["fields"].values())
    assert result["cell_gap"]["max"] > 100
    assert result["cell_gap"]["column"] in (1, 4)

    assert cell_gap(page, page)["max"] == 0

    # a button recoloured at equal luma is local AND colour only: the gap names the channel
    recoloured = compare(page, _page(button=(214, 68, 20)))
    assert abs(recoloured["fields"]["mean"]["delta"]) < 0.1
    assert recoloured["cell_gap"]["max"] > 20
    assert (recoloured["cell_gap"]["column"], recoloured["cell_gap"]["row"]) in ((2, 3), (3, 3), (2, 4), (3, 4))


def test_cell_gap_is_small_for_a_one_pixel_shift_and_absent_when_too_small():
    """It is coarse on purpose: a shift nobody would notice must not read like a mirror."""
    shifted = Image.new("RGB", (240, 160), (250, 250, 248))
    shifted.paste(_page(), (1, 0))
    assert cell_gap(_page(), shifted)["max"] < 5
    assert cell_gap(Image.new("RGB", (3, 3)), Image.new("RGB", (3, 3))) is None
    # the grid is relative, so two sizes of one picture line up
    assert cell_gap(_page(), _page().resize((480, 320), Image.NEAREST))["max"] < 0.01


# ── numbers that looked like answers and were not ────────────────────────────

def test_ratio_is_undefined_not_zero_when_grain_is_zero():
    """A lit orb on a flat ground: over half the neighbours are equal, so grain is 0.

    0.2.0 printed ratio 0.00, and its own footer says a low ratio means noise.
    """
    orb = _orb((120, 90), 40, 1.0)
    result = compare(orb, orb)
    assert result["fields"]["grain"]["reference"] == 0
    assert result["fields"]["ratio"]["reference"] is None
    assert result["fields"]["ratio"]["x"] is None
    assert any("grain is 0" in w for w in result["warnings"])

    cropped = orb.crop((90, 60, 150, 120))                 # the object itself: grain is real
    clean = compare(cropped, cropped)
    assert clean["fields"]["ratio"]["reference"] > 1
    assert clean["warnings"] == []


def test_form_is_not_reported_for_an_image_too_small_to_have_one(tmp_path, capsys):
    tiny = _orb((4, 4), 3, 1.0, w=8, h=8)
    result = compare(tiny, tiny)
    assert result["fields"]["form"]["reference"] is None
    assert result["fields"]["ratio"]["reference"] is None
    assert any("too few pixels" in w for w in result["warnings"])
    path = tmp_path / "tiny.png"
    tiny.save(path)
    code, out, _ = _run_cli(["compare", str(path), str(path)], capsys)
    assert code == 0 and "form" in out                     # and the table still prints


def test_step_must_be_a_positive_whole_number(tmp_path, capsys):
    """--step 0 was a traceback; --step -1 measured nothing and exited 0 with a table of zeros."""
    path = tmp_path / "orb.png"
    _orb((120, 90), 60, 1.0).save(path)
    for bad in ("0", "-1", "two"):
        code, out, _ = _run_cli(["compare", str(path), str(path), "--step", bad], capsys)
        assert code == 2, bad
        assert out == ""
    for bad in (0, -1):
        with pytest.raises(ValueError):
            measure(Image.open(path), step=bad)


def test_json_output_carries_the_warnings(tmp_path, capsys):
    """Warnings went to stderr only, so a script reading the JSON never saw them."""
    small, big = tmp_path / "small.png", tmp_path / "big.png"
    _orb((60, 45), 30, 1.0, w=120, h=90).save(small)
    _orb((120, 90), 60, 1.0).save(big)
    code, out, _ = _run_cli(["compare", str(small), str(big), "--allow-different-sizes", "--json"], capsys)
    assert code == 0
    assert any("not comparable" in w for w in json.loads(out)["warnings"])


def test_isolate_says_so_when_the_two_boxes_are_different_shapes(tmp_path, capsys):
    """On a Blender render a patch of lit floor joined one side's outline only.

    The boxes were 96x102 and 94x82, a different part of the ball was measured,
    and a sun at 0.6x strength read mean 136.24 against 136.66 with no warning.
    """
    ball = _orb((120, 80), 50, 1.0)
    with_floor = ball.copy()
    ImageDraw.Draw(with_floor).rectangle([100, 125, 140, 179], fill=(120, 120, 120))  # touches the ball
    a, b = tmp_path / "ball.png", tmp_path / "ball_floor.png"
    ball.save(a)
    with_floor.save(b)
    code, out, err = _run_cli(["compare", str(a), str(b), "--isolate", "--json"], capsys)
    assert code == 0
    result = json.loads(out)
    assert any("differently shaped boxes" in w for w in result["warnings"])
    assert result["isolate"]["reference_box"] != result["isolate"]["candidate_box"]

    # the same ball, smaller and elsewhere, keeps its shape: nothing to say
    moved = tmp_path / "moved.png"
    _orb((150, 100), 35, 1.0).save(moved)
    code, out, err = _run_cli(["compare", str(a), str(moved), "--isolate", "--json"], capsys)
    assert code == 0
    assert not any("differently shaped" in w for w in json.loads(out)["warnings"])


def test_specks_flags_an_empty_column_instead_of_printing_a_count_as_a_ratio(tmp_path, capsys):
    """With an empty column, spread was max/1: a page read 'spread 29583.00x'."""
    im = Image.new("RGB", (400, 200), (10, 12, 18))
    d = ImageDraw.Draw(im)
    for x in range(20, 90, 8):
        d.ellipse([x, 90, x + 3, 93], fill=(240, 240, 240))
    assert speck_density(im)["empty_columns"] == 3
    path = tmp_path / "specks.png"
    im.save(path)
    code, out, err = _run_cli(["specks", str(path), str(path)], capsys)
    assert code == 0
    assert "no specks at all" in err
    assert "x" not in out.splitlines()[1].split()[-1]      # the spread cell is a dash


def test_histogram_bins_can_be_chosen_for_highlights(tmp_path, capsys):
    """The default bands stop at 100, so a blown highlight sits in '>100' with the mid-greys."""
    soft = Image.new("RGB", (100, 100), (120, 120, 120))
    blown = soft.copy()
    ImageDraw.Draw(soft).rectangle([40, 40, 59, 59], fill=(230, 230, 230))
    ImageDraw.Draw(blown).rectangle([40, 40, 59, 59], fill=(255, 255, 255))
    assert histogram(soft) == histogram(blown)             # the default cannot tell them apart
    bins = (64, 128, 192, 235, 250)
    assert histogram(soft, bins)[">250"] == 0 and histogram(blown, bins)[">250"] == 4.0
    path = tmp_path / "blown.png"
    blown.save(path)
    code, out, _ = _run_cli(["histogram", str(path), "--bins", "64,128,192,235,250", "--json"], capsys)
    assert code == 0 and json.loads(out)[">250"] == 4.0
    code, _, _ = _run_cli(["histogram", str(path), "--bins", "200,100"], capsys)
    assert "increasing" in str(code)


def test_histogram_bins_refuse_nan_and_infinity(tmp_path, capsys):
    path = tmp_path / "grey.png"
    Image.new("L", (8, 8), 100).save(path)
    for bad in ("nan,1", "1,inf", "-inf,5"):
        code, _, err = _run_cli(["histogram", str(path), f"--bins={bad}"], capsys)
        assert code == 2 and "increasing numbers" in err, bad


def test_version_is_one_number_everywhere(capsys):
    """__version__ said 0.1.0 while the package was 0.2.0, and there was no --version."""
    pyproject = (Path(__file__).parent.parent / "pyproject.toml").read_text()
    declared = re.search(r'^version = "([^"]+)"', pyproject, re.M).group(1)
    assert pixeltruth.__version__ == declared
    code, out, _ = _run_cli(["--version"], capsys)
    assert code == 0 and declared in out


def test_an_srgb_profile_under_another_name_is_still_srgb():
    """Wikimedia thumbnails carry a compact sRGB profile whose whole name is "c2".

    Matching on the name called it a different colour space from sRGB, so a
    public photograph against its own JPEG copy raised a false warning. The
    primaries decide, not the name.
    """
    from types import SimpleNamespace
    from pixeltruth.cli import _same_colour_space

    srgb = ((0.4361, 0.2225, 0.0139), (0.3851, 0.7169, 0.0971), (0.1431, 0.0606, 0.7141))
    p3 = ((0.5151, 0.2412, -0.0011), (0.2920, 0.6922, 0.0419), (0.1571, 0.0666, 0.7841))
    c2 = SimpleNamespace(name="c2", data=b"compact", primaries=srgb)
    display_p3 = SimpleNamespace(name="Display P3", data=b"wide", primaries=p3)
    unreadable = SimpleNamespace(name="an unnamed profile", data=b"??", primaries=None)

    assert _same_colour_space(c2, None)                    # no profile is read as sRGB
    assert _same_colour_space(None, None)
    assert not _same_colour_space(display_p3, None)
    assert not _same_colour_space(display_p3, c2)
    assert not _same_colour_space(unreadable, None)        # cannot tell, so it is said
    assert _same_colour_space(unreadable, unreadable)      # byte for byte the same profile
