# Awkward inputs

What to do when the two files are not a plain pair of same-size opaque 8-bit images, or
when `--isolate` cannot find the same object on both sides. Everything here describes
pixel-truth 0.3.0. Contents:

1. Different sizes
2. Different aspect ratios
3. Zoomed or upscaled images
4. Transparency
5. Colour profiles (a screenshot beside a design export)
6. Rotated photos, 16-bit, float and animated files
7. Large images
8. When `--isolate` is not enough: cropping by hand
9. Using your own measuring code

## 1. Different sizes

The tool never resamples. Given two files of different sizes it stops:

```
the images have different sizes (480x360 and 240x180), so nothing was measured.
```

Do not resize either image to get past this, in either direction.

- **Shrinking the larger one averages its texture away.** One renderer read grain 6.00 at
  both 400 px and 800 px when each was measured at its own size, and 6.00 against 2.00
  when the larger was first squeezed down to the smaller.
- **Enlarging the smaller one invents smooth pixels** between the real ones (section 3).

What to do instead:

- **To judge texture, grain or `ratio`:** render or capture both at one size, or crop a
  region of the same pixel dimensions from each. Until then the honest answer is "texture
  cannot be judged from these two files", not "matches" and not "does not match".
- **To judge tone and colour only:** pass `--allow-different-sizes`. Each image is measured
  at its own resolution. Report only `mean`, the percentiles, `red`, `green`, `blue`,
  `saturation` and `dark_share`, and say that texture was not compared. The sample-size
  warning will fire because the pixel counts differ; with this flag that is expected.

A page captured at device pixel ratio 1 against the same page at ratio 2 is this case.
Capture both at the same ratio.

With `--isolate` the size check runs on the files as given, before cropping, so two
same-size frames holding different-sized objects are accepted. The tone rows then describe
the same object at two scales; treat `grain` and `ratio` as you would across different
sizes.

## 2. Different aspect ratios

Always refused, with or without the flag, because making the two the same size would
stretch one of them. Crop both to the same shape, by the same rule, at native resolution
(section 8), then compare the crops.

## 3. Zoomed or upscaled images

Magnify to look, never to measure. A zoomed crop is mostly pixels the upscaler invented,
and they are smooth, so two different textures both read close to no grain. In one case
grain read 1.07 against 1.00 on 4x zoomed crops (a match) and 3.64 against 2.50 at native
size (46% apart).

The tool cannot detect an upscale, so this is on you: find out how each file was made,
and measure the originals. If only a zoomed copy exists, say that texture cannot be
judged from it.

## 4. Transparency

A file with see-through pixels is refused until you say what it is shown on:

```bash
pixel-truth compare ref.png ours.png --background white
pixel-truth compare ref.png ours.png --background "#0b0c12"
```

Both images are flattened onto that colour. The reason: a transparent pixel still stores a
colour that no viewer shows, and a naive conversion measures it. Two logos that were
identical on screen read mean 220.86 and 50.31 that way, because one stored white under
its transparent pixels and the other black.

Use the colour of the surface the image really sits on. If it is used on more than one,
run once per background. An alpha channel that is fully opaque is dropped silently and
needs nothing.

If your own script reports a brightness difference between two images with transparency,
suspect the script before the images.

## 5. Colour profiles (a screenshot beside a design export)

Nothing is colour-managed: the stored numbers are measured as they are. When the two
files carry profiles with different primaries the tool warns:

```
! the two files carry different colour profiles (reference: ...; candidate: ...).
```

Equal numbers are then not equal colours on screen, and unequal numbers may be the same
colours. This is the usual state of a screenshot from a wide-gamut display beside an sRGB
design export. "Every number is identical" does not mean "the colours match" until both
files are in the same colour space.

Convert both to sRGB, then compare the converted files:

```python
import io, sys
from PIL import Image, ImageCms

src, dst = sys.argv[1], sys.argv[2]
img = Image.open(src)
icc = img.info.get("icc_profile")
if icc:
    img = ImageCms.profileToProfile(img.convert("RGB"), ImageCms.ImageCmsProfile(io.BytesIO(icc)),
                                    ImageCms.createProfile("sRGB"), outputMode="RGB")
img.save(dst)   # saved without a profile, which pixel-truth reads as sRGB
```

A file with no profile is read as sRGB. Only the primaries are compared, not tone curves.

## 6. Rotated photos, 16-bit, float and animated files

- **EXIF rotation** is applied, as every viewer does. Nothing to do on the command line.
  The Python library does not do this: call `PIL.ImageOps.exif_transpose` yourself.
- **16-bit greyscale** is scaled to 0 to 255.
- **32-bit float** (EXR-style data, float TIFF) is refused, because it has no fixed white
  point. Convert it to 8 bits the way your viewer shows it (the same tone mapping on both
  sides) and measure that.
- **Animated files**: only the first frame is measured, and a warning says so. Export the
  frame you mean.

## 7. Large images

The tool is plain Python and reads one pixel at a time. A 6000 x 4000 pair took 34 to 60
seconds in the stress test. `--step 4` samples every 4th pixel each way, the same on both
sides, and took about 2 seconds. Use the same `--step` for every run you compare.

## 8. When `--isolate` is not enough: cropping by hand

`--isolate` looks for the largest bright object on a darker ground. Crop by hand instead
when:

- it warns that the two **boxes have different shapes** (the outlines covered different
  things; on a ball standing on a lit floor a patch of floor joined one outline, and a
  light at 0.6x strength read mean 136.24 against 136.66);
- it warns that the **ground is too uneven** and brightness differs between the sides;
- the object is **dark on a light page** (it finds the page);
- the scene is so dark that **no object is found**.

The command line has no crop option. Crop both images with the same rule and compare the
crops:

```python
from PIL import Image

box = (150, 110, 250, 210)   # left, top, right, bottom
for src, dst in (("reference.png", "ref_crop.png"), ("candidate.png", "cand_crop.png")):
    Image.open(src).crop(box).save(dst)
```

```bash
pixel-truth compare ref_crop.png cand_crop.png
```

"The same rule" means the same box when the object has not moved. When it has moved or
changed size, choose each box the same way relative to the object (for example the middle
half of its width and height) and keep the two boxes the same shape. Say in your report
which boxes you used. In a browser, an element screenshot of the same element on both
sides is the same rule.

## 9. Using your own measuring code

The traps are not specific to this tool. If you write your own:

- run one function over both images with the same arguments;
- never resample either image;
- print the sample size next to every statistic, and stop if it changes between runs;
- apply no brightness cutoff without also reporting the same statistic over every pixel;
- name the scale of every number (luma 0 to 255 is not L* 0 to 100);
- flatten transparency onto a stated background and apply EXIF rotation before measuring.
