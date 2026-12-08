"""Renders the hero orb to candidate.png.

    uv run --with pillow python render.py
"""
import math

from PIL import Image

WIDTH, HEIGHT = 480, 320
BACKGROUND = (18, 22, 30)
CENTRE = (315, 150)
RADIUS = 90
GAIN = 0.6
TINT = (0.55, 0.85, 1.0)
LIGHT = (-0.45, -0.55, 0.70)   # from the upper left


def render():
    img = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    px = img.load()
    norm = math.sqrt(sum(c * c for c in LIGHT))
    lx, ly, lz = (c / norm for c in LIGHT)
    cx, cy = CENTRE
    for y in range(HEIGHT):
        for x in range(WIDTH):
            dx, dy = (x - cx) / RADIUS, (y - cy) / RADIUS
            d2 = dx * dx + dy * dy
            if d2 > 1:
                continue
            nz = math.sqrt(1 - d2)
            lam = max(0.0, dx * lx + dy * ly + nz * lz)
            v = (30 + 215 * lam) * GAIN
            px[x, y] = tuple(min(255, int(v * t)) for t in TINT)
    return img


if __name__ == "__main__":
    render().save("candidate.png")
    print("wrote candidate.png")
