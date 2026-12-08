"""Build the stress-test fixture corpus for pixel-truth.

Run from the repo root with the dev environment:

    .venv/bin/python evals/stress/make_fixtures.py

Needs Pillow, numpy and matplotlib (fixture generation only; the package itself
needs only Pillow). Everything is seeded, so a re-run gives the same pixels.
The Blender renders are made by blender_render.py and the NASA photograph is
downloaded once; see fixtures/SOURCES.md.
"""

from __future__ import annotations

import io
import struct
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageCms

OUT = Path(__file__).parent / "fixtures"
OUT.mkdir(exist_ok=True)
RNG = np.random.default_rng(20261207)


def save(img: Image.Image, name: str, **kw) -> Path:
    path = OUT / name
    img.save(path, **kw)
    return path


def arr(img: Image.Image) -> np.ndarray:
    return np.asarray(img).astype(np.float64)


def from_arr(a: np.ndarray, mode: str = "RGB") -> Image.Image:
    return Image.fromarray(np.clip(np.rint(a), 0, 255).astype(np.uint8), mode)


# ---------------------------------------------------------------- base scenes

def orb(w=480, h=360, centre=(240, 180), radius=110, gain=1.0, bg=(10, 12, 18),
        tint=(1.0, 0.82, 0.62), grain_sd=0.0, seed=1) -> Image.Image:
    """A sphere lit from the upper left on a dark ground."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    nx = (xx - centre[0]) / radius
    ny = (yy - centre[1]) / radius
    r2 = nx * nx + ny * ny
    inside = r2 <= 1.0
    nz = np.sqrt(np.clip(1.0 - r2, 0, 1))
    lx, ly, lz = -0.5, -0.6, 0.62
    lam = np.clip(nx * lx + ny * ly + nz * lz, 0, 1)
    shade = (30 + 215 * lam) * gain
    out = np.empty((h, w, 3))
    for c in range(3):
        out[..., c] = np.where(inside, shade * tint[c], bg[c])
    if grain_sd:
        noise = np.random.default_rng(seed).normal(0, grain_sd, (h, w, 1))
        out = out + np.where(inside[..., None], noise, 0)
    return from_arr(out)


def _font(size: int):
    for path in ("/System/Library/Fonts/Supplemental/Arial.ttf",
                 "/System/Library/Fonts/Helvetica.ttc",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def page(w=800, h=600, scale=1, button=(37, 99, 235), cards=3, words=None,
         dark=False) -> Image.Image:
    """A drawn web page: nav bar, headline, body lines, cards, one button."""
    s = scale
    bg = (17, 19, 24) if dark else (250, 250, 248)
    ink = (236, 236, 232) if dark else (24, 26, 32)
    soft = (60, 64, 74) if dark else (226, 228, 232)
    card = (30, 33, 40) if dark else (255, 255, 255)
    im = Image.new("RGB", (w * s, h * s), bg)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w * s, 56 * s], fill=card)
    d.line([0, 56 * s, w * s, 56 * s], fill=soft, width=s)
    d.ellipse([24 * s, 16 * s, 48 * s, 40 * s], fill=ink)
    words = words or ["Measure", "the", "object,", "not", "the", "frame"]
    d.text((60 * s, 18 * s), "Fixture", font=_font(20 * s), fill=ink)
    for i, label in enumerate(("Docs", "Pricing", "About")):
        d.text(((560 + i * 80) * s, 20 * s), label, font=_font(15 * s), fill=ink)
    d.text((40 * s, 96 * s), " ".join(words[:3]), font=_font(40 * s), fill=ink)
    d.text((40 * s, 146 * s), " ".join(words[3:]), font=_font(40 * s), fill=ink)
    for i in range(3):
        d.rectangle([40 * s, (216 + i * 18) * s, (520 - i * 70) * s, (224 + i * 18) * s], fill=soft)
    d.rounded_rectangle([40 * s, 290 * s, 200 * s, 334 * s], radius=8 * s, fill=button)
    d.text((72 * s, 301 * s), "Get started", font=_font(16 * s), fill=(255, 255, 255))
    for i in range(cards):
        x0 = (40 + i * 250) * s
        d.rounded_rectangle([x0, 380 * s, x0 + 220 * s, 560 * s], radius=10 * s,
                            fill=card, outline=soft, width=s)
        d.rectangle([x0 + 16 * s, 396 * s, x0 + 204 * s, 480 * s],
                    fill=((90 + 50 * i) % 255, 150, (200 - 40 * i) % 255))
        d.rectangle([x0 + 16 * s, 498 * s, x0 + 150 * s, 508 * s], fill=ink)
        d.rectangle([x0 + 16 * s, 520 * s, x0 + 190 * s, 528 * s], fill=soft)
    return im


def landscape(seed: int, w=480, h=320) -> Image.Image:
    """A procedural 'generated image' stand-in: sky, sun, ridges, haze.

    Two seeds give two different pictures of the same prompt, which is what
    two runs of an image generator give you.
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    t = yy / h
    sky = np.stack([40 + 190 * t, 70 + 120 * t, 140 + 40 * t], axis=-1)
    sx, sy = rng.uniform(0.2, 0.8) * w, rng.uniform(0.25, 0.45) * h
    glow = np.exp(-(((xx - sx) ** 2 + (yy - sy) ** 2) / (2 * 55.0 ** 2)))
    out = sky + glow[..., None] * np.array([120, 90, 40])
    for layer in range(4):
        base = h * (0.5 + 0.11 * layer)
        ridge = np.zeros(w)
        for octave in range(1, 6):
            ridge += np.sin(np.arange(w) * 0.008 * 2 ** octave + rng.uniform(0, 6.28)) \
                * (34 / octave) * rng.uniform(0.6, 1.2)
        below = yy > (base + ridge)[None, :]
        shade = np.array([70, 60, 80]) * (1 - 0.2 * layer) * (0.55 + 0.15 * layer)
        haze = 0.35 * (1 - layer / 4)
        col = shade * (1 - haze) + np.array([200, 150, 130]) * haze
        out = np.where(below[..., None], col, out)
    out += rng.normal(0, 2.0, (h, w, 1))
    return from_arr(out)


# ---------------------------------------------------------------- file helpers

def png16_rgb(path: Path, a16: np.ndarray) -> None:
    """Write a 16-bit-per-channel RGB PNG by hand (Pillow cannot save one)."""
    h, w, _ = a16.shape
    raw = b"".join(b"\x00" + a16[y].astype(">u2").tobytes() for y in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 16, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def icc_matrix_profile(desc: str, red, green, blue, gamma=2.2) -> bytes:
    """A minimal ICC v2 matrix/TRC display profile, built by hand.

    Primaries are given as D50-adapted XYZ. Used to make a Display P3 tagged
    file without shipping anyone else's profile.
    """
    def s15(v):
        return struct.pack(">i", int(round(v * 65536)))

    def xyz(v):
        return b"XYZ \x00\x00\x00\x00" + b"".join(s15(c) for c in v)

    def pad(b):
        return b + b"\x00" * (-len(b) % 4)

    d = desc.encode("ascii") + b"\x00"
    desc_tag = (b"desc\x00\x00\x00\x00" + struct.pack(">I", len(d)) + d
                + b"\x00" * 4 + b"\x00" * 4 + b"\x00" * 2 + b"\x00" + b"\x00" * 67)
    cprt_tag = b"text\x00\x00\x00\x00" + b"No copyright, generated for a test fixture\x00"
    trc = b"curv\x00\x00\x00\x00" + struct.pack(">I", 1) + struct.pack(">H", int(round(gamma * 256)))
    tags = [
        (b"desc", pad(desc_tag)), (b"cprt", pad(cprt_tag)),
        (b"wtpt", xyz((0.9642, 1.0, 0.8249))),
        (b"rXYZ", xyz(red)), (b"gXYZ", xyz(green)), (b"bXYZ", xyz(blue)),
        (b"rTRC", pad(trc)), (b"gTRC", pad(trc)), (b"bTRC", pad(trc)),
    ]
    offset = 128 + 4 + 12 * len(tags)
    table, body = b"", b""
    for sig, data in tags:
        table += sig + struct.pack(">II", offset + len(body), len(data))
        body += data
    size = offset + len(body)
    header = (
        struct.pack(">I", size) + b"\x00" * 4 + struct.pack(">I", 0x02400000)
        + b"mntrRGB XYZ " + struct.pack(">6H", 2026, 12, 7, 0, 0, 0)
        + b"acsp" + b"\x00" * 4 + b"\x00" * 4 + b"\x00" * 4 + b"\x00" * 4 + b"\x00" * 8
        + struct.pack(">I", 0) + s15(0.9642) + s15(1.0) + s15(0.8249)
        + b"\x00" * 4 + b"\x00" * 16 + b"\x00" * 28
    )
    assert len(header) == 128, len(header)
    return header + struct.pack(">I", len(tags)) + table + body


# ---------------------------------------------------------------- build

def main() -> None:
    made: list[str] = []

    def keep(img, name, **kw):
        save(img, name, **kw)
        made.append(name)

    # -- A. matplotlib renders (a different tool from the one under test)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    def chart(changed: bool):
        x = np.linspace(0, 10, 200)
        fig, ax = plt.subplots(figsize=(6.4, 4.0), dpi=100)
        ax.plot(x, np.sin(x), color="#1f77b4", lw=2, label="sin")
        ax.plot(x, np.cos(x) * (0.8 if changed else 1.0), color="#d62728" if changed else "#ff7f0e",
                lw=2, label="cos")
        ax.fill_between(x, 0, np.sin(x) * 0.3, alpha=0.3)
        ax.set_title("Fixture chart")
        ax.legend(loc="upper right")
        ax.grid(True, alpha=0.3)
        buf = io.BytesIO()
        fig.savefig(buf, format="png")
        plt.close(fig)
        return Image.open(buf).convert("RGB")

    keep(chart(False), "mpl_ref.png")
    keep(chart(True), "mpl_changed.png")

    # -- B. web-page-like screenshots
    ref_page = page()
    keep(ref_page, "page_ref.png")
    # A red-orange close to the blue button in Rec.709 luma (blue is 95.6, this is 99.3).
    keep(page(button=(214, 73, 22)), "page_button_hue.png")
    keep(page(cards=2), "page_missing_card.png")
    keep(page(words=["Compare", "one", "render,", "but", "one", "thing"]), "page_text_changed.png")
    keep(page(dark=True), "page_dark.png")
    shifted = Image.new("RGB", ref_page.size, (250, 250, 248))
    shifted.paste(ref_page, (1, 0))
    keep(shifted, "page_shift_1px.png")
    keep(ref_page.transpose(Image.FLIP_LEFT_RIGHT), "page_mirrored.png")
    keep(page(scale=2), "page_2x.png")                  # device pixel ratio 2
    keep(page(w=800, h=700), "page_taller.png")         # another aspect ratio

    # -- C. photograph (NASA, public domain; see SOURCES.md)
    src = OUT / "_earth_src.jpg"
    if src.exists():
        photo = Image.open(src).convert("RGB")
        keep(photo, "photo_earth.png")
        keep(photo, "photo_earth_q30.jpg", quality=30)
        keep(photo, "photo_earth_q90.jpg", quality=90)
        keep(from_arr(arr(photo) * 1.12), "photo_earth_brighter.png")
        keep(photo.transpose(Image.FLIP_LEFT_RIGHT), "photo_earth_mirrored.png")
        keep(photo.transpose(Image.ROTATE_180), "photo_earth_rot180.png")

    # -- D. generated-image look-alikes (procedural stand-ins, two seeds)
    keep(landscape(1), "gen_seed1.png")
    keep(landscape(2), "gen_seed2.png")

    # -- E. traps
    base = orb(grain_sd=3.0)
    keep(base, "orb.png")
    keep(orb(gain=0.6, grain_sd=3.0), "orb_dim.png")
    keep(orb(centre=(330, 230), radius=70, grain_sd=3.0), "orb_moved_small.png")
    keep(orb(centre=(330, 230), radius=70, gain=0.6, grain_sd=3.0), "orb_moved_small_dim.png")
    keep(orb(centre=(241, 180), grain_sd=3.0), "orb_shift_1px.png")
    keep(orb(w=240, h=180, centre=(120, 90), radius=55, grain_sd=3.0), "orb_half_size.png")

    # same histogram, different structure
    lit = arr(orb(w=192, h=192, centre=(96, 96), radius=400, tint=(1.0, 0.8, 0.63)))
    keep(from_arr(lit), "samehist_lit.png")
    flat = lit.reshape(-1, 3).copy()
    np.random.default_rng(7).shuffle(flat)
    keep(from_arr(flat.reshape(lit.shape)), "samehist_shuffled.png")
    tiles = [lit[y:y + 48, x:x + 48] for y in range(0, 192, 48) for x in range(0, 192, 48)]
    order = np.random.default_rng(7).permutation(16)
    rows = [np.concatenate([tiles[i] for i in order[r * 4:(r + 1) * 4]], axis=1) for r in range(4)]
    keep(from_arr(np.concatenate(rows, axis=0)), "samehist_tiles_swapped.png")

    # resized with different interpolation, from one 4x source
    big = orb(w=1920, h=1440, centre=(960, 720), radius=440, grain_sd=12.0)
    keep(big.resize((480, 360), Image.NEAREST), "resize_nearest.png")
    keep(big.resize((480, 360), Image.BILINEAR), "resize_bilinear.png")
    keep(big.resize((480, 360), Image.LANCZOS), "resize_lanczos.png")

    # failure mode 3: a magnified crop
    keep(orb(grain_sd=2.5, seed=3), "native_ref.png")
    keep(orb(grain_sd=5.0, seed=4), "native_rougher.png")
    for name in ("native_ref", "native_rougher"):
        im = Image.open(OUT / f"{name}.png").crop((180, 120, 300, 240))
        keep(im.resize((480, 480), Image.BICUBIC), f"{name}_crop_4x.png")

    # JPEG against PNG of the same picture
    keep(base, "orb_q90.jpg", quality=90)
    keep(base, "orb_q30.jpg", quality=30)

    # colour profiles: same numbers under two profiles, and a real conversion
    srgb = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
    p3_bytes = icc_matrix_profile("Fixture P3 (D50 adapted primaries, gamma 2.2)",
                                  (0.5151, 0.2412, -0.0011), (0.2920, 0.6922, 0.0419),
                                  (0.1571, 0.0666, 0.7841))
    (OUT / "fixture_p3.icc").write_bytes(p3_bytes)
    made.append("fixture_p3.icc")
    p3 = ImageCms.ImageCmsProfile(io.BytesIO(p3_bytes))
    colourful = page(button=(230, 30, 40))
    keep(colourful, "profile_srgb_tagged.png", icc_profile=srgb.tobytes())
    keep(colourful, "profile_untagged.png")
    keep(colourful, "profile_p3_tagged_same_numbers.png", icc_profile=p3_bytes)
    converted = ImageCms.profileToProfile(colourful, srgb, p3, outputMode="RGB")
    keep(converted, "profile_p3_converted.png", icc_profile=p3_bytes)

    # transparency: the same visible picture with different hidden pixels
    w, h = 320, 240
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    dist = np.hypot(xx - 160, yy - 120)
    alpha = np.clip((90 - dist) / 12, 0, 1)                # a soft-edged disc
    colour = np.array([230.0, 140.0, 40.0])
    for name, hidden in (("white", 255.0), ("black", 0.0)):
        rgb = np.where(alpha[..., None] > 0, colour, hidden)
        rgba = np.dstack([rgb, alpha[..., None] * 255])
        keep(from_arr(rgba, "RGBA"), f"alpha_straight_hidden_{name}.png")
    premult = np.dstack([colour * alpha[..., None], alpha[..., None] * 255])
    keep(from_arr(premult, "RGBA"), "alpha_premultiplied.png")
    straight = Image.open(OUT / "alpha_straight_hidden_white.png")
    for name, bgc in (("white", (255, 255, 255)), ("black", (0, 0, 0))):
        flatbg = Image.new("RGBA", straight.size, bgc + (255,))
        keep(Image.alpha_composite(flatbg, straight).convert("RGB"), f"alpha_flattened_on_{name}.png")
    opaque = base.convert("RGBA")
    keep(opaque, "orb_rgba_opaque.png")
    la = Image.merge("LA", (straight.convert("RGB").convert("L"), straight.getchannel("A")))
    keep(la, "alpha_grey_la.png")
    pal = base.convert("P", palette=Image.ADAPTIVE, colors=64)
    keep(pal, "orb_palette64.png")
    keep(base.convert("P", palette=Image.ADAPTIVE, colors=255), "orb_palette_transparent.png",
         transparency=0)

    # bit depth and modes
    grey = base.convert("L")
    keep(grey, "orb_grey8.png")
    Image.fromarray((np.asarray(grey).astype(np.uint16) * 257)).save(OUT / "orb_grey16.png")
    made.append("orb_grey16.png")
    png16_rgb(OUT / "orb_rgb16.png", np.asarray(base).astype(np.uint16) * 257)
    made.append("orb_rgb16.png")
    Image.fromarray((np.asarray(grey).astype(np.float32) / 255.0)).save(OUT / "orb_float32.tiff")
    made.append("orb_float32.tiff")
    Image.fromarray(np.asarray(grey).astype(np.int32) * 257).save(OUT / "orb_int32.tiff")
    made.append("orb_int32.tiff")
    keep(base.convert("1"), "orb_1bit.png")
    keep(base.convert("CMYK"), "orb_cmyk.jpg", quality=95)
    keep(base, "orb_rgb_q95.jpg", quality=95)
    keep(base, "orb.webp", lossless=True)
    keep(base, "orb.bmp")
    keep(base, "orb.tiff")

    # EXIF orientation: stored sideways or upside down, displayed upright
    exif = Image.Exif()
    exif[0x0112] = 6                                     # display by rotating 90 degrees clockwise
    keep(base.transpose(Image.ROTATE_90), "orb_exif_rot6.jpg", quality=95, exif=exif)
    exif3 = Image.Exif()
    exif3[0x0112] = 3                                    # stored upside down
    keep(base.transpose(Image.ROTATE_180), "orb_exif_rot3.jpg", quality=95, exif=exif3)

    # sizes
    tiny = orb(w=8, h=8, centre=(4, 4), radius=3)
    keep(tiny, "tiny_8x8.png")
    keep(orb(w=8, h=8, centre=(4, 4), radius=3, gain=0.6), "tiny_8x8_dim.png")
    keep(Image.new("RGB", (1, 1), (128, 128, 128)), "one_pixel.png")
    keep(Image.new("RGB", (1, 500), (128, 128, 128)), "strip_1x500.png")
    keep(page(w=1500, h=1000, scale=4), "large_6000x4000.png")
    keep(page(w=1500, h=1000, scale=4, button=(200, 40, 40)), "large_6000x4000_changed.png")

    # flat and noise frames
    keep(Image.new("RGB", (480, 360), (0, 0, 0)), "black.png")
    keep(Image.new("RGB", (480, 360), (255, 255, 255)), "white.png")
    keep(Image.new("RGB", (480, 360), (128, 128, 128)), "grey128.png")
    for seed in (11, 12):
        n = np.random.default_rng(seed).integers(0, 256, (360, 480, 3))
        keep(from_arr(n), f"noise_seed{seed}.png")

    # hue: one colour swapped for another of the same luma and saturation
    keep(Image.new("RGB", (480, 360), (255, 0, 0)), "hue_red.png")      # luma 54.2
    keep(Image.new("RGB", (480, 360), (0, 76, 0)), "hue_green.png")     # luma 54.4

    # HDR-like: a smooth highlight, and the same picture with the top clipped
    yy, xx = np.mgrid[0:360, 0:480].astype(np.float64)
    hot = 60 + 400 * np.exp(-(((xx - 300) ** 2 + (yy - 140) ** 2) / (2 * 60.0 ** 2)))
    tone = 255 * (1 - np.exp(-hot / 140.0))               # a soft shoulder
    keep(from_arr(np.dstack([tone, tone * 0.97, tone * 0.9])), "hdr_tonemapped.png")
    keep(from_arr(np.dstack([hot, hot * 0.97, hot * 0.9])), "hdr_clipped.png")
    small_hot = 90 + 300 * np.exp(-(((xx - 300) ** 2 + (yy - 140) ** 2) / (2 * 22.0 ** 2)))
    keep(from_arr(np.dstack([np.minimum(small_hot, 235)] * 3)), "highlight_soft.png")
    keep(from_arr(np.dstack([np.where(small_hot > 150, 255, small_hot)] * 3)), "highlight_blown.png")

    # dark scenes: a change entirely below the usual cutoffs
    dark = arr(orb(gain=0.14, bg=(8, 9, 12), grain_sd=0.6))
    keep(from_arr(dark), "dark_scene.png")
    crushed = np.where(dark < 14, dark * 0.2, dark)
    keep(from_arr(crushed), "dark_scene_crushed.png")
    trench = arr(base).copy()
    trench[250:330, :, :] = np.where(arr(base)[250:330] < 40, 1.0, arr(base)[250:330])
    keep(from_arr(trench), "orb_with_trench.png")

    # more than one frame
    frames = [base, base.transpose(Image.FLIP_LEFT_RIGHT)]
    frames[0].save(OUT / "two_frames.gif", save_all=True, append_images=frames[1:], duration=200)
    made.append("two_frames.gif")

    # files that are not usable images
    (OUT / "not_an_image.png").write_text("this is a text file with a .png name\n")
    (OUT / "empty.png").write_bytes(b"")
    whole = (OUT / "orb.png").read_bytes()
    (OUT / "truncated.png").write_bytes(whole[: len(whole) // 2])
    made += ["not_an_image.png", "empty.png", "truncated.png"]

    total = sum((OUT / n).stat().st_size for n in made)
    print(f"{len(made)} files, {total / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
