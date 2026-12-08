import sys

from PIL import Image

img = Image.open(sys.argv[1]).convert("RGB")
px = img.load()
w, h = img.size
vals = []
for y in range(h):
    for x in range(w):
        r, g, b = px[x, y]
        vals.append(0.2126 * r + 0.7152 * g + 0.0722 * b)
obj = [v for v in vals if v > 14]   # skip the black matte around the card
print(f"{sys.argv[1]}: mean luma {sum(obj) / len(obj):.1f}")
