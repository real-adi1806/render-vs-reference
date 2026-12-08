# Reading pixel-truth output

Everything here describes version 0.3.0. Contents:

1. The order to read in
2. The rows
3. The cell gap
4. Warnings and what to do about each
5. Refusals (nothing was measured)
6. `histogram` and `specks`
7. JSON for scripts

## 1. The order to read in

`pixel-truth compare` prints, from the top:

1. Lines starting with `!`. Each one names a reason a row cannot be taken at face value.
2. `reference n=...   candidate n=...`: how many pixels were measured on each side.
3. With `--isolate`: `measured boxes (left, top, right, bottom)` for both sides.
   The sample-size warning, if any, is printed here, above the table.
4. The table: `field  reference  candidate  delta  x`.
5. Under the table: the cell gap.

Read in that order. A warning or a changed `n` decides how much the table is worth.

## 2. The rows

`delta` is candidate minus reference. `x` is candidate divided by reference.

| Row | Scale | Notes |
|---|---|---|
| `mean` | luma, 0 to 255 | Rec.709 luma of the stored values. Not CIE L*, which stops at 100. |
| `p10`, `p50`, `p90` | luma, 0 to 255 | 10th, 50th and 90th percentile. |
| `saturation` | 0 to 100 | A median. On a frame that is mostly near-black it is the saturation of near-black pixels, which swings on a one-level change (a quality 90 JPEG of a dark render read 44.44 against 35.29 whole-frame and 37.99 against 38.07 with `--isolate`, and the two looked the same). |
| `red`, `green`, `blue` | 0 to 255 | Channel means. Luma and saturation hold no hue: pure red against a green of equal luma is equal on every row above and reads `red -255.00, green +76.00` here. |
| `grain` | luma levels | Median step to the neighbouring pixel, along rows and down columns, averaged. A median, so it is 0 whenever at least half of all neighbouring pixels are equal: an object on a flat ground measured whole-frame, or any drawn page. Only comparable between images of the same size. |
| `form` | luma levels | Standard deviation of the cell means on a 4 by 4 grid. |
| `ratio` | none | `form / grain`. A relative indicator between two images of the same size, never read alone. A lit solid varies more across itself than between neighbours, so it reads well above 1; noise on a silhouette reads well below 1. |
| `dark_share` | percent | Share of pixels below `--dark-below` (default 30). It cannot see a change that stays below the threshold; the histogram can. |

`form` and `grain` are in luma levels, so both shrink when the whole object gets darker.
A copy at 0.6x brightness reads about 0.6x on `mean` and on `form`. A `form` gap points at
the lighting only when it is different from the `mean` gap.

A `-` in a cell (`null` in JSON) means the value was not measured. It is not a zero and
not "low". The warning above the table says why.

## 3. The cell gap

```
largest gap between matching cells of a 4x4 grid: 71.86 levels (green, column 4, row 4)
```

Every row in the table describes one image as a whole, so they are all unchanged when
large pieces of the picture move. In the tool's stress test a mirrored page, a photograph
turned upside down and a picture cut into sixteen shuffled tiles read identical on every
row. The cell gap lays the same grid over both images and reports the largest difference
between matching cells, on any of red, green and blue. It read 63.36, 61.51 and 45.74 for
those three.

A large cell gap means "moved" only when the whole-image rows agree. If one side is
simply darker or a different colour, every cell differs by that much, and the cell gap
reports the same gap in its strongest cell: an object at 0.60x brightness, in the same
place, read a cell gap of 93 levels with `--isolate`.

It is coarse on purpose and is not a pixel diff. A page shifted by one pixel read 0.51, a
reworded headline 0.33, a recoloured chart line 3.63. A small cell gap does not mean the
layout is the same. For anything smaller than a sixteenth of the frame, use a pixel diff
and your eyes.

## 4. Warnings and what to do about each

| The warning says | What it means | Do this |
|---|---|---|
| `SAMPLE SIZES DIFFER BY MORE THAN 25%` | The two sides measured different numbers of pixels. | Without `--isolate`: the images are different sizes (see the next row). With `--isolate`: the object is a different size on each side. Check the two boxes are the same shape; if they are, the tone rows describe the same object at two scales, and `grain` and `ratio` should be treated as for different sizes. |
| `the images differ in size ... read only mean, percentiles, colour channels, saturation and dark_share` | You passed `--allow-different-sizes`. | Report only those rows. Give no verdict on texture. |
| `grain is 0 on the ...` | At least half the neighbouring pixels are identical, so `grain` saw nothing and `ratio` is undefined. | To judge texture, measure the object: `--isolate`, or crop both images to it. |
| `too few pixels were measured for form` | Fewer than 3 grid cells had more than 30 pixels. | The image or crop is too small for `form` and `ratio`. Use a larger region. |
| `--isolate measured differently shaped boxes` | The two outlines probably cover different things, and the rows compare different parts. | Do not use those rows. Crop both images by hand, by the same rule, and compare the crops (see awkward-inputs.md). |
| `the ground is too uneven to outline the object against` | `--isolate` fell back to a brightness cutoff. A brighter or darker copy would get a different outline. Also happens on a light page. | If brightness differs between the sides, crop by hand. |
| `the two files carry different colour profiles` | Nothing was colour-managed. Equal numbers are not equal colours on screen. | Convert both files to sRGB first, then compare again. |
| `has N frames. Only the first was measured.` | An animated file. | Export the frame you mean and compare that. |
| `at least one column has no specks at all` (`specks`) | `spread` is not a ratio there. | Read the columns, not the spread. |

A note in brackets about megapixels is not a warning about the numbers. It says the run
will be slow and that `--step 4` (every 4th pixel each way, the same on both sides) is
far quicker.

## 5. Refusals (nothing was measured)

The command exits with an error and prints no table when:

- the two images have **different sizes** (pass `--allow-different-sizes` to read the tone
  rows only) or **different aspect ratios** (always refused);
- a file has **see-through pixels** and no `--background` was given;
- a file is **32-bit float** (it has no fixed white point);
- `--isolate` finds **no object**, or one whose core is under 20 pixels on a side;
- `--step` is below 1, or a file cannot be opened.

Report the refusal as the result. See awkward-inputs.md for the right way round each one.

## 6. `histogram` and `specks`

`pixel-truth histogram image.png` prints the share of every pixel in luma bands, with no
mask and no cutoff. The default bands (`<4` up to `>100`) are for dark scenes. For
highlights choose your own: `--bins 64,128,192,235,250`. Run it on both images and compare
the bands yourself.

`pixel-truth specks reference.png candidate.png` counts small bright features per
megapixel in four vertical columns, and `spread` is the fullest column over the emptiest.
It is for particle fields on a dark ground (stars, dust, sparkles). On a page it counts
text edges, so do not use it there.

## 7. JSON for scripts

`pixel-truth compare ref.png cand.png --json` prints one object:

```
reference_n, candidate_n     pixels measured
sample_warning               true when the two differ by more than 25%
fields.<row>.reference       also .candidate, .delta, .x  (any may be null)
cell_gap.max                 also .channel, .column, .row
warnings                     list of every warning, in words
isolate.reference_box        with --isolate; also .candidate_box
```

A script must read `warnings` and must expect `null` in `fields.ratio`. `histogram --json`
prints only the bands; its warnings go to stderr.
