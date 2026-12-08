---
name: pixel-truth
description: Compare a rendered image with a reference image by measurement, using the pixel-truth command-line tool, so that the numbers describe the object and nothing is called a match on numbers alone. Use whenever there are two images to compare and the question is whether or how they differ in brightness, exposure, shadows, contrast, colour, hue or warmth, saturation, texture, grain or lighting, even if nobody asks for a measurement. Typical cases are a render, screenshot, canvas or WebGL frame, or generated image against a mockup, design export, video frame or earlier build; two versions or before and after screenshots ("is it closer now?", "did the colours shift?"); a quick yes or no question such as "does this match the reference?" or "is this the same exposure as that one?"; a script, metric or similarity score whose verdict on two images needs checking, or one that got worse after a fix or disagrees with what the eye sees; and checking a visual diagnosis that someone else wrote. Also use when writing your own code to measure one image against another. Not for creating, editing, converting or combining images, for describing a single image with no reference, or for setting up pixel-diff snapshot tests.
---

# pixel-truth

A single number about an image is easy to fool. It can be precise, believable and about
the wrong thing: the background instead of the object, the pixels that survived a cutoff,
the smoothing added by a zoom. This skill is a routine for comparing a candidate image
with a reference so that what you report is about the object, and so that you never call
two images a match because some numbers agree.

It uses the `pixel-truth` command-line tool. The same rules hold if you write your own
measuring code: one function on both sides, same arguments, native resolution, sample
size printed.

## Setup

Run `pixel-truth --version`. This skill describes version 0.3.0 or later. If the command
is missing, or `--version` is an error (older versions did not have it), run the current
one without installing anything (needs [uv](https://docs.astral.sh/uv/)):

```bash
uvx --from git+https://github.com/real-adi1806/render-vs-reference pixel-truth compare reference.png candidate.png
```

or install it: `pip install git+https://github.com/real-adi1806/render-vs-reference`
(Python 3.9 or later; the only dependency is Pillow). Say which you used.

## The routine

1. **Get both images in the same state.** Same size in pixels, same viewport and device
   pixel ratio, same moment (scroll position, animation frame, hover), same content. For
   one component in a browser, capture the element, not the page.

2. **Look before you measure.** Open both image files and look at them, then at the region
   in question. A missing element, a different pattern, wrong text or a shifted layout is
   obvious to the eye and nearly invisible to every statistic below. If the picture
   already answers the question, say so. The numbers are for what the eye cannot judge,
   such as "is ours 10% darker?".

3. **Measure both sides with one command**, reference first:

   ```bash
   pixel-truth compare reference.png candidate.png             # whole frame
   pixel-truth compare reference.png candidate.png --isolate   # the main bright object only
   pixel-truth compare reference.png candidate.png --json      # for scripts; includes every warning
   ```

   Use `--isolate` when the subject is a different size or in a different place in the two
   images. A whole-frame number then blends object and background in a different ratio on
   each side, so it describes the blend.

4. **Read the output from the top.** Lines starting with `!` say when a row cannot be
   taken at face value; they are printed above the table. Then `n`, the number of pixels
   measured on each side. With `--isolate`, then the two measured boxes. Only then the
   rows. If a warning says the two sides were not measured alike, fix that first; do not
   explain it away.

5. **Before any claim about tone** (too dark, too light, shadows, contrast), run the
   histogram on each image. It counts every pixel, with no mask and no cutoff:

   ```bash
   pixel-truth histogram reference.png
   pixel-truth histogram candidate.png
   ```

6. **Change one thing, capture again, run the identical command.**

7. **If a fix made the numbers worse, suspect the measurement before the fix.** Did `n`
   move? Did the crop, the mask or the size change between runs?

If the tool refuses a file (different sizes, see-through pixels, a float image), the
refusal is the finding. Do not work around it by resizing or converting a file yourself
until you have read [references/awkward-inputs.md](references/awkward-inputs.md).

## Reading the table

`x` is candidate divided by reference: 1.00 is equal, 0.60 means the candidate has 60% of
the reference's value.

| Row | What it is | A gap usually points at |
|---|---|---|
| `mean`, `p50` | luma, 0 to 255 (not CIE L*, which stops at 100) | overall brightness |
| `p10`, `p90` | the dark end and the bright end | shadows, highlights |
| `dark_share` | percent of pixels below `--dark-below` (default 30) | crushed or missing shadows |
| `saturation` | median, 0 to 100 | washed-out or oversaturated colour |
| `red`, `green`, `blue` | channel means, 0 to 255 | a hue change that brightness cannot show |
| `grain` | median luma step between neighbouring pixels | fine texture: noise, dither, compression |
| `form` | spread of the cell averages on a 4 by 4 grid | large-scale shading, but only when its `x` differs from `mean`'s (a uniformly darker copy reads the same `x` on both) |
| `ratio` | `form / grain`, compared between the two images only | a lit solid (high) against noise on a shape (low) |
| cell gap (line under the table) | largest difference between matching cells of a 4 by 4 grid | when the rows above agree: something is in a different place. When they already differ: the same brightness or colour gap seen in one cell, not a sign that anything moved |

A `-` in a row means "not measured", not zero. Details for every row and every warning are
in [references/reading-the-output.md](references/reading-the-output.md).

## Traps, as a checklist

Each of these produced a confident, wrong answer on real work or in the tool's own stress
test. They share one cause: something other than the object was measured.

- [ ] **Sizes differ.** Never resize either image to make them comparable. Shrinking
      averages texture away and enlarging invents smooth pixels, so `grain` and `ratio`
      then describe the resampling. Render or crop both to one size. Across different
      sizes only the tone rows mean anything, and a texture verdict cannot be given.
- [ ] **`n` differs between the sides or between runs.** The two samples are not the same
      population. A cutoff ("pixels brighter than X") is the usual cause: darken something
      and its pixels leave the sample, so the average of the rest goes up.
- [ ] **The object moved or changed size.** A whole frame or a fixed box measures a
      different mix on each side. Use `--isolate`, then check that the two boxes it prints
      have the same shape.
- [ ] **The image was zoomed or upscaled before measuring.** Measure originals at native
      size. The tool cannot detect an upscale.
- [ ] **Every row agrees.** That proves nothing about position or small details. Read the
      cell gap, and look at the pictures.
- [ ] **A row moved.** That is not yet a visible change. Read `delta` as well as `x`: a
      ratio looks dramatic when the values are small (grain 3.00 against 2.00 is x 0.67
      and one level). Whole-frame `saturation` on a mostly dark frame swings between copies
      that look the same; check it with `--isolate` before reporting it.
- [ ] **Someone handed you a diagnosis.** Measure the premise directly before following
      the prescription. Confirm it plainly if it holds.

The cases behind these, with their numbers, are in
[references/failure-modes.md](references/failure-modes.md).

## What the numbers can and cannot say

**A large gap is a finding. State it plainly**, with the number: "the object is 0.60x as
bright". The caution below applies to "matches", not to "differs". If you were asked to
check a claim and your measurement agrees with it, say it is confirmed.

**Agreeing numbers only fail to find a difference.** Two images can agree on every row
and look nothing alike: in the tool's stress test a page mirrored left to right, and a
picture cut into sixteen shuffled tiles, read the same as the original on every row. So
do not write "matches". Write what you looked at, which rows agree, which differ and what
was not checked.

**Answer the question that was asked first**, then add caveats. If the eye and the
numbers disagree, trust the eye that something differs and use the numbers to say how.

**Use a different instrument** when the question is not about tone, colour or texture:

| Question | Use instead |
|---|---|
| Which pixels changed? Is it shifted by a pixel? | a pixel diff such as `pixelmatch` or `odiff` |
| Is it the right size, position or alignment? | the DOM (`getBoundingClientRect`), not pixels |
| Can the user actually tap it? | a hit test (`document.elementFromPoint`) |
| Is the text right? | read the DOM or the source |
| Are these particles spread the same way? | `pixel-truth specks reference.png candidate.png` (small bright features on a dark ground) |

## Reporting

Close with this shape, kept short. `Warnings` and `Agrees` can be dropped when empty.
Always keep `Not checked`: it is the line that stops a reader taking "no difference
found" for "identical".

```
Looked at:   both images at native size; <what you saw>
Measured:    pixel-truth compare <ref> <candidate> [--isolate]   n = <ref> / <candidate>
Warnings:    <any "!" lines and what you did about each, or "none">
Differs:     <row> <ref> -> <candidate> (x <ratio>): <what that means in plain words>
Agrees:      <rows>
Not checked: <what these numbers cannot show: layout, text, other states>
Verdict:     "differs in <...>; change <one thing>"  or
             "no difference found in what was measured, and none visible"
```

## Reference files

- [references/reading-the-output.md](references/reading-the-output.md): every row, every
  warning and what to do about it, the JSON fields. Read when a warning appears or a row
  shows `-`.
- [references/awkward-inputs.md](references/awkward-inputs.md): different sizes,
  transparency, colour profiles, rotated photos, 16-bit and float files, large images,
  dark objects on light pages, cropping by hand. Read when the tool refuses a file or
  `--isolate` warns.
- [references/failure-modes.md](references/failure-modes.md): the eight ways a pixel
  measurement lied, each with its tell and its fix. Read when a number surprises you or
  when writing your own measuring code.
