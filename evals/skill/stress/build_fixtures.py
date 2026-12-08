"""Generate the stress fixtures. Run: .venv/bin/python evals/skill/stress/build_fixtures.py
Deterministic (seeded). Needs Pillow and numpy only."""
import io, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageCms

OUT = Path(__file__).resolve().parent / "fixtures"
rng = np.random.default_rng(7)


def sphere(w, h, cx, cy, r, peak, bg_lo=40, bg_hi=62):
    y, x = np.mgrid[0:h, 0:w].astype(float)
    bg = bg_lo + (bg_hi - bg_lo) * (x / w)
    d2 = (x - cx) ** 2 + (y - cy) ** 2
    inside = d2 < r * r
    nx, ny = (x - (cx - r * .3)) / r, (y - (cy - r * .3)) / r
    shade = np.clip(1 - 0.55 * np.sqrt(nx * nx + ny * ny), 0.15, 1)
    lum = np.where(inside, peak * shade, bg)
    lum = lum + rng.normal(0, 1.2, lum.shape)
    rgb = np.stack([lum * 1.0, lum * 0.92, lum * 0.82], -1)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))


def s1():
    d = OUT / "s1-moved-brighter"; d.mkdir(exist_ok=True)
    sphere(400, 300, 200, 150, 95, 215).save(d / "reference.png")
    sphere(400, 300, 300, 205, 58, 215 * 1.12).save(d / "candidate.png")


def s2():
    d = OUT / "s2-p3-banner"; d.mkdir(exist_ok=True)
    w, h = 320, 200
    y, x = np.mgrid[0:h, 0:w]
    base = np.zeros((h, w, 3), np.uint8)
    base[:] = (236, 112, 38)          # brand orange (inside sRGB)
    base[:60] = (24, 44, 96)          # navy header
    base[150:] = (245, 240, 232)      # cream footer
    base[70:140, 40:140] = (30, 150, 120)
    srgb = Image.fromarray(base)
    p3 = Path("/System/Library/ColorSync/Profiles/Display P3.icc").read_bytes()
    conv = ImageCms.profileToProfile(srgb, ImageCms.createProfile("sRGB"),
                                     ImageCms.ImageCmsProfile(io.BytesIO(p3)), outputMode="RGB")
    conv.save(d / "browser_screenshot.png", icc_profile=p3)   # P3 file, same colours on screen
    srgb.save(d / "design_export.png")                         # no profile = sRGB


def s3():
    d = OUT / "s3-fade-gif"; d.mkdir(exist_ok=True)
    ref = sphere(240, 180, 120, 90, 60, 210, 30, 44)
    ref.save(d / "reference.png")
    arr = np.asarray(ref).astype(float)
    frames = []
    gains = [0.10, 0.25, 0.4, 0.55, 0.7, 0.8, 0.86, 0.9, 0.92, 0.93]   # ends at 0.93x
    for g in gains:
        frames.append(Image.fromarray(np.clip(arr * g, 0, 255).astype(np.uint8)))
    frames[0].save(d / "loader.gif", save_all=True, append_images=frames[1:], duration=120, loop=0)


def s4():
    d = OUT / "s4-hdr-float"; d.mkdir(exist_ok=True)
    ref = sphere(240, 180, 120, 90, 60, 200, 30, 44)
    ref.save(d / "reference.png")
    a = np.asarray(ref).astype(float) / 255
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    lin = lin * 2.0                                  # one stop (x2 linear) brighter; the max ends up 0.982, so nothing is clipped
    f = Image.fromarray(lin[..., 1].astype(np.float32), mode="F")
    # RGB float TIFF is not writable by Pillow; use three-channel via tifffile-free route: save luma float TIFF.
    f.save(d / "render_linear.tif")


for f in (s1, s2, s3, s4):
    f()
print("ok")
