# render-vs-reference

[![tests](https://github.com/real-adi1806/render-vs-reference/actions/workflows/tests.yml/badge.svg)](https://github.com/real-adi1806/render-vs-reference/actions/workflows/tests.yml)
[![licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)
[![python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](pyproject.toml)

**Measure a render against a reference image without lying to yourself.** The
command it installs is called `pixel-truth`.

Pixel-diff tools tell you *that* two images differ. This tells you *how*, in
numbers you can act on. More importantly, it is built to stop the eight specific
ways those numbers quietly come out wrong.

## Quick start

```bash
pip install git+https://github.com/real-adi1806/render-vs-reference
pixel-truth compare reference.png yours.png --isolate
```

Or run it without installing anything (needs [uv](https://docs.astral.sh/uv/)):

```bash
uvx --from git+https://github.com/real-adi1806/render-vs-reference pixel-truth compare reference.png yours.png --isolate
```

Needs only Pillow. Python 3.9 or later.

## A real example

Clone the repository to get the two example images, then measure them:

```bash
git clone https://github.com/real-adi1806/render-vs-reference
cd render-vs-reference
pip install .
python examples/make_examples.py
pixel-truth compare examples/lit.png examples/shuffled.png
```

The two example images contain **exactly the same pixel values**. `lit.png` is
a lit, curved surface; `shuffled.png` is those same pixels in a random order.

| `lit.png` | `shuffled.png` |
|---|---|
| ![a lit, curved surface](examples/lit.png) | ![the same pixels in random order](examples/shuffled.png) |

```
  reference n=36864   candidate n=36864

  field         reference  candidate     delta       x
  ----------------------------------------------------
  mean             109.81     109.81     +0.00    1.00
  p10               44.81      44.81     +0.00    1.00
  p50              117.57     117.57     +0.00    1.00
  p90              160.09     160.09     +0.00    1.00
  saturation        36.84      36.84     +0.00    1.00
  red               75.89      75.89     +0.00    1.00
  green            120.13     120.13     +0.00    1.00
  blue             107.51     107.51     +0.00    1.00
  grain              2.00      40.27    +38.27   20.14
  form              40.16       0.92    -39.25    0.02
  ratio             20.08       0.02    -20.06    0.00
  dark_share         1.48       1.48     +0.00       -

  largest gap between matching cells of a 4x4 grid: 71.86 levels (green, column 4, row 4)
  the rows above describe each image as a whole; this one is about where things are.
  ratio is form/grain: a lit solid is well above 1, noise on a shape is below.
```

Read that: every histogram statistic is identical, because the pixels are the
same. A tool that compares distributions would call these a perfect match. One
is an object and the other is static, and `ratio` says so with a single number:
20 for the shaded surface, 0.02 for the noise. The line under the table says
the same thing another way: laid on the same grid, one corner of the two
pictures differs by 72 levels.

---

## Why this exists

It was extracted from a real project: rebuilding an interactive site against a
reference, where every "match" had to be defended with a number.

Four times, the numbers were confidently wrong. Not noisy: precise,
believable, and pointing at the wrong conclusion. One of
them produced a fix that made every metric worse.

Each one has the same shape: **you measured something other than the object.**

| # | The lie | What it cost |
|---|---|---|
| 1 | A fixed box on a moving object | Same element, same build, measured `86.4` and `157.9` |
| 2 | A threshold mask hides your own change | Built a fix; every number got worse; the sample had shrunk 12,554 → 11,034 |
| 3 | A magnified crop measures the upscaling | Grain read `1.07 vs 1.00`, a match. Native: `3.64 vs 2.50`, 46% off |
| 4 | Two scales wearing one name | `p90 105.0` quoted as CIE L\*, which caps at 100 |

**[docs/FAILURE-MODES.md](docs/FAILURE-MODES.md) is the real content of this
repo.** The code is the smaller half.

---

## What it measures

| | |
|---|---|
| `mean p10 p50 p90` | luma, **0-255**, named so you cannot confuse it with L\* |
| `dark_share` | fraction below a threshold you choose |
| `saturation` | median, 0-100 |
| `red green blue` | channel means, 0-255. Luma and saturation hold no hue: a red and a green of the same brightness read equal on every row above |
| `grain` | median absolute luma delta to the neighbouring pixel, looking along rows and down columns and averaging the two: *surface texture* |
| `form` | sd of 4×4 cell means: *variation across the object* |
| `ratio` | `form / grain`. Shown as `-` when grain is 0, because it is then undefined, not low |
| cell gap | under the table: the largest difference between matching cells of a 4×4 grid laid over both images, on any of red, green and blue, with which cell |

`grain` is a neighbour statistic, so it belongs to an image's own pixel grid
and is only comparable between images of the **same size** (see below). It is
a median, so it reads 0 whenever at least half of all neighbouring pixels are
identical: an object on a flat ground measured whole-frame, or any drawn page.
The command line says so when that happens. To measure an object's texture,
measure the object (`--isolate`, or a crop).

**The cell gap is the only row about where things are.** Every other row
describes one image as a whole, so a mirrored page, a photograph turned upside
down and a picture cut into tiles and shuffled all read identical on every one
of them. The cell gap reads 63, 62 and 46 levels for those three, and 0.5 for a
page shifted by one pixel. It is coarse on purpose: a change smaller than a cell
is diluted by the rest of the cell (a reworded headline read 0.33), and it is
not a pixel diff.

**`ratio` is the one worth knowing about.** It is a relative indicator for
comparing two images of the same size, not an absolute scale: there is no
calibrated number at which a surface becomes "a solid", and the 20 and 0.02
in the example above only mean something next to each other. A lit solid varies more *across
itself* than *between neighbouring pixels*, so its ratio is well above 1. Noise
painted on a silhouette goes the other way, well below 1. A histogram cannot tell those
apart (two images with identical distributions can be a shaded object and
static, as the example above shows), but this can, and it is a single number
(compared between two images, never read alone).

`form` and `grain` are in luma levels, so they shrink when the whole object gets
darker. A copy at 0.6x brightness reads about 0.6x on `mean` and on `form`. A
`form` gap points at the lighting only when it differs from the `mean` gap.

---

## Use it on your own images

Give it two images, the reference first and yours second. Any format Pillow can
open works.

```bash
# the main event: one instrument, both sides, same arguments
pixel-truth compare ref.png ours.png --isolate

# every pixel, no mask, no threshold. run this BEFORE concluding anything
# about tone, because a masked percentile can say the opposite
pixel-truth histogram ours.png

# small-feature density across four vertical columns
pixel-truth specks ref.png ours.png

# machine-readable for CI. Every warning is in the "warnings" list
pixel-truth compare ref.png ours.png --json

# a large image: sample every 4th pixel each way, the same on both sides
pixel-truth compare ref.png ours.png --step 4
```

### The picture that gets measured

The numbers are only about your picture if the tool reads the file the way a
viewer shows it. Four kinds of file used to be read differently, each giving a
precise, wrong answer, so each is now handled out loud:

- **Transparency.** A PNG with see-through pixels has no colour there until it
  sits on something, and the colour stored underneath is never seen. Such a
  file is refused until you say what it is shown on:
  `pixel-truth compare ref.png ours.png --background white` (a name or a hex
  such as `"#0b0c12"`). Both images are flattened onto it. An alpha channel that
  is fully opaque is simply dropped.
- **Rotation.** A photo stored sideways with "rotate me" in its EXIF is turned
  upright first, as every viewer does.
- **Bit depth.** 16-bit greyscale is scaled to 0 to 255. A 32-bit float image
  has no fixed white point and is refused: convert it to 8 bits the way your
  viewer shows it.
- **Colour profiles.** Nothing is colour-managed: the stored numbers are
  measured as they are. If the two files carry profiles with different
  primaries (say sRGB and Display P3, which is what a Mac screenshot beside a
  design export usually is), a warning says so, because equal numbers are then
  not equal colours. Convert both to sRGB first.

Only the first frame of an animated file is measured, and that is said too.

The default histogram bands (`<4` up to `>100`) are for dark scenes. For
highlights choose your own: `pixel-truth histogram ours.png --bins 64,128,192,235,250`.

### Images of different sizes

Nothing is ever resampled. Each image is measured at its own native resolution,
and the command line stops if the two files are not the same size:

- **Different sizes, same shape** (say 400 x 400 and 800 x 800): refused, because
  grain and `ratio` are not comparable between pixel grids. The same renderer
  gave grain 6.00 at both sizes when each was measured natively, and 6.00 against
  2.00 when the larger was first squeezed down to the smaller. Render or crop
  both to one size. `--allow-different-sizes` measures them natively anyway and
  prints a warning that grain and `ratio` are not comparable; read only the
  tone rows (`mean`, percentiles, `saturation`, `dark_share`) from that run.
- **Different aspect ratios** (say 1000 x 500 and 800 x 600): always refused,
  with or without the flag, because making them the same size would stretch one.
  Crop both to the same shape.

With `--isolate` the check runs on the files as given, before they are cropped
to the object, so two same-size frames with different-sized objects are fine.

With `--isolate`, the cell gap is measured between the two cropped cores, not between the whole frames.

### `--isolate`

Finds the object, draws its outline, and measures the middle of the outline's
bounding box (a 25% inset), which drops the rim. The largest bright region says
where the object is. The outline is everything connected to it that differs
from the ground (the median of the frame's border), lighter or darker, by more
than the ground's own noise. So a darker copy of the same object gets the same
outline, and the same part of it is measured.

The boxes it measured are printed (`left, top, right, bottom`). Read them. The
same object keeps its shape when it moves or scales, so if the two boxes are
different shapes the outlines did not cover the same thing, and a warning says
so. This happens on real renders: on a ball standing on a lit floor, a patch of
floor joined the outline on one side only, and a light at 0.6x strength read
`mean 136.24` against `136.66`. When you see that warning, crop both images to
the object by hand, by the same rule.

Use it whenever the thing you care about **moves, scales or travels**. A fixed
rectangle mixes object with background in a ratio that changes every frame, so
you are measuring an accidental blend. If no object is found, or its core is
under 20 pixels on a side, the command line stops with an error and measures
nothing, rather than measuring the background. If the ground is too uneven to
outline against (the outline would cover more than half the frame), it falls
back to the bright region alone and says so. That outline moves with
brightness, so crop both sides by hand if their brightness differs.

It looks for a bright object. On a dark object over a light page it finds the
page, so crop both images to the object yourself, by the same rule on both
sides.

---

## As a library

```python
from PIL import Image
from pixeltruth import isolate, core_box, measure, compare, histogram, cell_gap, to_rgb

ref  = Image.open("reference.png")
ours = Image.open("ours.png")

# only needed for files with see-through pixels: say what they sit on.
# measure() raises ValueError on one that has not been flattened.
ref, ours = to_rgb(ref, (255, 255, 255)), to_rgb(ours, (255, 255, 255))

# isolate the subject on each side, then measure only that
mask = isolate(ours)
if mask:
    ours = ours.crop(core_box(mask))

print(measure(ours))
print(compare(ref, ours)["fields"]["p50"])
print(histogram(ours))          # unmasked, every pixel
print(cell_gap(ref, ours))      # where the two differ most, on a 4x4 grid
```

The library takes Pillow images as you give them. It does not read EXIF
orientation or colour profiles; the command line does. Apply
`PIL.ImageOps.exif_transpose` yourself if your files are photographs.

`measure()` returns a `Stats` dataclass. **`Stats.n` is the sample size and it
is not decoration.** If `n` changes between runs of the same instrument, the
sample changed and your statistics are not comparable. `compare()` sets
`sample_warning` when the two sides differ by more than 25%, and lists in
`warnings`, in words, every reason a row cannot be taken at face value.

---

## Use it as a Claude skill

The repository also carries a skill for [Claude Code](https://code.claude.com/docs/en/skills)
in [`skills/pixel-truth/`](skills/pixel-truth/). It teaches Claude the routine this tool
is built around: look first, one command on both sides, read the warnings and the sample
size before the rows, never resize to make two images comparable, and never write
"matches" because some numbers agree. Claude loads it by itself when you ask it to
compare two images.

Install it as a plugin (this repository is its own plugin marketplace):

```bash
claude plugin marketplace add real-adi1806/render-vs-reference
claude plugin install pixel-truth@render-vs-reference
```

Inside a Claude Code session the same two steps are
`/plugin marketplace add real-adi1806/render-vs-reference` and
`/plugin install pixel-truth@render-vs-reference`. Recent versions of Claude Code
also take one line that does both:

```text
/plugin install pixel-truth --marketplace real-adi1806/render-vs-reference
```

The skill then appears as `/pixel-truth:pixel-truth`. To get a newer version later:
`claude plugin update pixel-truth@render-vs-reference`.

Or copy the folder, with no plugin system involved. For all your projects:

```bash
git clone https://github.com/real-adi1806/render-vs-reference
cp -R render-vs-reference/skills/pixel-truth ~/.claude/skills/
```

For one project, copy it to `.claude/skills/pixel-truth/` in that repository instead and
commit it. Copied this way the skill is `/pixel-truth`.

The skill is instructions only: a `SKILL.md` and three reference files, no scripts and no
hooks. It still needs the `pixel-truth` command, and it tells Claude how to run or install
it (the Quick start above).

**What it does and does not do, measured.** On 14 tasks built around the traps in this
README, two Claude models (Haiku and Sonnet) caught the planted trap in 49 of 56 runs with
no skill at all (probably because the tool's own warnings already put most traps in front
of them; that reason was not tested). With a first draft of this skill it was 54 of 56,
and with the text that ships it was 56 of 56 (two runs per task and model). Nearly all of the difference is one task: comparing images of different
sizes, where without the skill the models mostly resized one image and then judged its
texture. What the skill changes more broadly is habit. With it, models opened and looked
at the images in 45 of 56 runs (18 of 56 without), and said what they had not checked in
50 of 56 answers (2 of 56 without). It costs about 13 percent more per run for Haiku and
22 percent for Sonnet. Small
samples, graded by a model, so read small differences as noise.

Whether Claude loads the skill by itself depends on the model. On four requests written
after the description was final, Sonnet loaded it for both that needed it (one run) and
Haiku in 4 of 6 tries; neither loaded it for the two that did not. If it does not load,
ask for it by name.

The tasks, every answer, the grades and how to rerun them are in
[evals/](evals/README.md), with the write-up in
[evals/skill/AFTER-POLISH.md](evals/skill/AFTER-POLISH.md).

---

## The rule

> **One instrument, both sides, same arguments, native resolution, sample size
> printed.**

Everything here enforces some part of that. `compare()` runs identical code over
both images. The command line never resamples: it stops on images of different
sizes or shapes rather than squeeze one to match. `measure()` always reports `n`. `luma()` says which scale it is in
its own docstring.

---

## Tests

The tests are written as the failure modes. Modes 1 and 3 are rebuilt as tests
that construct the situation and assert the right answer; modes 2 and 4 are
covered by property checks (an unmasked histogram sees the dark pixels, `luma()`
is 0 to 255). One test asserts that a **fixed box still gets it wrong**, so the
fixture cannot silently stop demonstrating the bug. Another makes the
sample-size warning fire. Command-line tests check that `--isolate` refuses to
measure a frame with no object or an object too small to inset, and says so
when the ground is too uneven to outline against. A lit sphere at 0.6x
brightness, bigger and elsewhere in the frame, must read 0.6x (within 0.02 on
`mean`, 0.03 on `form`), and its outline must match the bright copy's on two
grounds, one lighter and one darker than its shadow side.

The size rules have tests too: the command line refuses a grain comparison
between a 100 px and a 200 px render of the same noise, measures each natively
(and says the result is not comparable) when given `--allow-different-sizes`,
and refuses differing aspect ratios with or without it. Grain is checked on
horizontal and vertical stripes, which it used to read as 0 and 200.

`tests/test_stress_regressions.py` holds one test for each thing the 0.3.0
stress run found: transparent pixels, 16-bit and float files, EXIF rotation,
colour profiles, a hue swap, a mirrored page, a zero grain, a too-small sample,
bad `--step` values, and `--isolate` boxes of different shapes. 20 of those 21
tests fail on 0.2.0. A 22nd, added after a later review, checks that
`histogram --bins` refuses nan and infinity.

```bash
pip install ".[dev]" && pytest -q
```

A test that only checked "the function returns a number" would have passed
throughout every incident described here.

---

## What this is not

- **Not a pixel-diff.** It will not tell you which pixels changed. Use
  `odiff` or `pixelmatch` for that. The cell gap says roughly where two images
  differ most; changed text, or anything else smaller than a sixteenth of the
  frame, barely moves it.
- **Not colour-managed.** It measures stored numbers and warns when the two
  files' profiles differ. It does not convert between them.
- **Not fast on big images.** It is plain Python, one pixel at a time: a
  6000 x 4000 pair took 34 to 60 seconds here, depending on the Python version
  and what else the machine was doing. `--step 4` took about 2.
- **Not perceptual.** No SSIM, no CIEDE2000. It reports simple statistics with
  honest provenance, because the failures above were never about the
  sophistication of the metric.
- **Not a judge.** Numbers falsify; they do not verify. Three matching
  statistics out of twenty means nothing, and two images can match on every
  statistic here and still look nothing alike. **Look at the picture.**

That last point is the one I would keep if I could keep only one.

---

## Changes

See [CHANGELOG.md](CHANGELOG.md). 0.3.0 is the result of a stress run over a
mixed corpus of renders, drawn pages, a photograph and awkward file formats;
the full table of cases is in
[evals/stress/STRESS-REPORT.md](evals/stress/STRESS-REPORT.md).

## Citing it

If you use it in research, GitHub's "Cite this repository" button (from
`CITATION.cff`) gives the citation.

## Contributing

Contributions are welcome, particularly new failure modes. If a measurement has
lied to you in a way not documented here, that is the most valuable thing you
could add: open an issue with the two images and the command you ran.

MIT licence.
