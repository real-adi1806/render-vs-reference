---
name: pixel-truth
description: Check whether a render, screenshot, canvas, WebGL scene or generated image really matches a reference image, with measurements that cannot quietly lie. Use this whenever you are about to say a visual change "matches", "looks right", "is fixed" or "is closer to the design"; whenever the user gives a reference to match (a mockup, Figma export, screenshot, video frame, another site); when comparing before and after screenshots; when tuning brightness, shadows, contrast, colour, texture, grain or noise; when a visual metric moved the wrong way after a fix; and when another agent hands you a visual diagnosis to act on. Use it even if the user only asks "does this look right?".
---

# pixel-truth

Saying a picture matches is easy and usually unchecked. Measuring it is better, but a
single number is easy to fool: it can be precise, believable and wrong. This skill is a
routine for comparing a candidate image with a reference so that the numbers you report
are about the object, and so that you never call something a match on numbers alone.

The routine uses the `pixel-truth` command-line tool. The rules apply just as much if you
write your own measurement code.

## Setup

Check whether the tool is available with `pixel-truth --help`. If it is not, run it
without installing anything (needs [uv](https://docs.astral.sh/uv/)):

```bash
uvx --from git+https://github.com/real-adi1806/pixel-truth pixel-truth compare ref.png ours.png
```

or install it with `pip install "pixel-truth @ git+https://github.com/real-adi1806/pixel-truth"`
(Python 3.9 or later; its only dependency is Pillow). Say which one you used.

## The routine

1. **Capture both sides in the same state.** Same viewport, same device pixel ratio, same
   moment (scroll position, animation frame, hover), same content. In a browser, screenshot
   the element itself (Playwright's `locator.screenshot()`) rather than the full page when
   you care about one component. If the reference is a different size, leave it: the tool
   downscales the larger side and never upscales the smaller, because upscaling invents
   smooth neighbouring pixels and fakes a match.

2. **Look before you measure.** Open both images at native size and view them side by side,
   then zoom into the region in question. Magnify to look, never to measure. Many
   differences (a missing element, a different pattern, wrong text, misalignment) are
   obvious to the eye and invisible to every statistic below. If the picture already shows
   the answer, report it; the numbers are for what the eye cannot judge, like "is ours 10%
   darker?".

3. **Measure both sides with one command.**

   ```bash
   pixel-truth compare reference.png candidate.png             # whole frame
   pixel-truth compare reference.png candidate.png --isolate   # just the main object
   pixel-truth compare reference.png candidate.png --json      # for scripts
   ```

   Use `--isolate` whenever the subject is a different size or in a different place in the
   two images. A whole-frame or fixed-crop number blends object and background in a
   different ratio on each side, so it measures the blend, not the object. `--isolate` finds
   the largest **bright** connected region and measures the middle of it. On a dark object
   over a light page it will lock onto the background instead, so in that case crop both
   images to the object yourself, with the same rule on both sides, and compare the crops.

4. **Read the sample size first.** Each side reports `n`, the number of pixels measured. If
   the tool prints `SAMPLE SIZES DIFFER BY MORE THAN 25%`, stop and fix the capture or the
   crop: the two sides are not the same population and every row is suspect.

5. **Before any claim about tone** (too dark, too light, shadows, contrast), run the
   unmasked histogram on both images:

   ```bash
   pixel-truth histogram reference.png
   pixel-truth histogram candidate.png
   ```

   It counts every pixel with no mask and no cutoff. A statistic over "pixels brighter than
   X" only describes the pixels that survived the cutoff, and can point the opposite way.

6. **Change one thing, re-capture, re-measure with the identical command.**

7. **If a fix makes the numbers worse, suspect the measurement before the fix.** Did `n`
   move? Did the crop, mask or scale change between runs? Only then conclude the fix was
   wrong.

## Reading the numbers

The `x` column is candidate divided by reference, so 1.00 means equal and 0.60 means the
candidate has 60% of the reference's value.

| Field | What it is | A gap usually points at |
|---|---|---|
| `mean`, `p50` | luma, 0 to 255 (Rec.709, not CIE L*, which stops at 100) | overall brightness or exposure |
| `p10` / `p90` | the darkest tenth / brightest tenth | shadows / highlights |
| `dark_share` | percent of pixels below `--dark-below` (default 30) | crushed or missing deep shadows |
| `saturation` | median, 0 to 100 | washed-out or oversaturated colour |
| `grain` | median luma step between neighbouring pixels | fine surface texture: noise, dither, compression |
| `form` | spread of the 16 cell averages on a 4 by 4 grid | large-scale shading: lighting, gradients, vignette |
| `ratio` | `form / grain` | well above 1 is a smoothly lit object; well below 1 is noise on a shape |

For particle fields (stars, dust, sparkles), `pixel-truth specks reference.png candidate.png`
counts small bright features per megapixel in four vertical columns; a high `spread` means
they are clumped to one side.

## What the numbers can and cannot tell you

**Numbers can only rule things out.** A large gap proves a difference. Matching numbers
prove nothing: two images can share every statistic here and look nothing alike (the
tool's own demo has two images with identical pixel values, one a lit, curved surface and
one static). So:

- Never report "matches" because the numbers agree. Report what you looked at, which
  numbers agree, which differ, and what is still unchecked.
- If the eye and the numbers disagree, trust the eye for *that* something differs, and use
  the numbers to say *how*.

**Pick the right instrument.** Pixel statistics are the wrong tool for:

| Question | Use instead |
|---|---|
| Which pixels changed? | a pixel diff such as `pixelmatch` or `odiff` |
| Is it the right size, position or alignment? | the DOM (`getBoundingClientRect`), not pixels |
| Can the user actually tap it? | a hit test (`document.elementFromPoint`); a pseudo-element can enlarge the tap area without changing the element's box |
| Is the text right? | read the DOM or the source |

## The four ways a pixel measurement lies

All four were seen on real work, and all four produce a confident, precise, wrong answer.
They share one cause: **something other than the object was measured.**

1. **A fixed box on a moving object.** Tell: the same element, same build, measures very
   differently in two captures (real case: mean 86.4 in one crop, 157.9 in another). Fix:
   `--isolate`, or crop to the object on both sides by the same rule.
2. **A threshold mask hides your own change.** Tell: after you darken something, `n` shrinks
   and the masked average goes *up* (real case: 12,554 pixels became 11,034). The darkened
   pixels fell below the cutoff and left the sample. Fix: always print `n`; run the unmasked
   histogram.
3. **A magnified crop measures the upscaler.** Tell: two images that look different "match"
   on grain once zoomed (real case: 1.07 against 1.00 at 4x zoom, but 3.64 against 2.50 at
   native size, 46% apart). Fix: measure at native resolution; downscale the larger side,
   never upscale.
4. **Two scales wearing one name.** Tell: an "L*" value above 100 (real case: p90 105.0, which
   was really luma on 0 to 255). Fix: name the scale everywhere. pixel-truth is luma, 0 to
   255, throughout.

The full write-ups are in
[docs/FAILURE-MODES.md](https://github.com/real-adi1806/pixel-truth/blob/main/docs/FAILURE-MODES.md).
They apply to any measurement code, not just this tool: same function on both sides, same
crop rule, `n` printed, no upscaling.

## When someone else hands you a visual diagnosis

Test the premise before you follow the prescription. If a subagent, a teammate or an
earlier step says "the shading is inverted, bisect the lighting code", measure the thing
directly first. In a real case that diagnosis would have cost hours; measuring the source
asset took ten minutes and showed the shading was correct all along. The analysis had
measured frames in which the object sat behind frosted glass.

## Reporting

Close with this shape, kept short:

```
Looked at:   both images at native size; zoomed into <region>
Measured:    pixel-truth compare <ref> <candidate> [--isolate]   n = <ref> / <candidate>
Differs:     <field> <ref> -> <candidate> (x <ratio>): <what that means in plain words>
Agrees:      <fields>
Not checked: <what these numbers cannot show, e.g. layout, text, other states>
Verdict:     "differs in <...>; change <one thing>"  or
             "no difference found in what was measured, and none visible"  (never "matches")
```
