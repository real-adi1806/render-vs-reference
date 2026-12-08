# Changelog

## 0.3.0

Found by a stress run over 75 cases of mixed origin (Blender and matplotlib
renders, drawn web pages, a NASA photograph, odd file formats, and the traps in
[docs/FAILURE-MODES.md](docs/FAILURE-MODES.md)). Every number below was produced by that
run. The cases, commands and timings are in
[evals/stress/STRESS-REPORT.md](evals/stress/STRESS-REPORT.md).

Nothing about how `mean`, the percentiles, `saturation`, `grain`, `form`, `dark_share` or
the speck counts are calculated has changed. On ordinary opaque 8-bit images those rows
read exactly what 0.2.0 read. What changed is which picture is measured for unusual
files, what is said next to the numbers, and three new rows.

### The picture measured was not the picture shown

- **Transparency.** Pillow's `convert("RGB")` drops the alpha channel and exposes the
  colour stored under transparent pixels, which no viewer shows. Two PNGs that look
  identical read `mean 220.86` and `mean 50.31`. A file with see-through pixels is now
  refused until you say what it sits on: `--background white` (a name or hex), or
  `to_rgb(image, background)` in the library. Both images are flattened onto it. Fully
  opaque alpha is dropped silently, as before. Palette PNGs with a transparent index are
  covered too.
- **16-bit greyscale.** `convert("RGB")` clips instead of scaling, so a normal 16-bit
  PNG read `mean 255.00` on every row. It is now scaled to 0 to 255 and reads the same
  as its 8-bit copy.
- **32-bit float.** A 0.0 to 1.0 float TIFF clipped to black and read `mean 0.00`. Float
  images have no fixed white point, so they are now refused with a message saying so.
- **EXIF orientation.** A JPEG stored sideways with "rotate me" in its EXIF was measured
  sideways: the pair was refused for "different aspect ratios", and an upside-down file
  was measured upside down (`--isolate` read `mean 130.17` against `126.61` for the same
  picture). The orientation is now applied, as every viewer does.
- **Animated files.** Only the first frame is measured. That is now said.
- **Colour profiles.** The same numbers under sRGB and under a wide-gamut profile are
  different colours on screen, and 0.2.0 reported every row identical with no comment.
  Nothing is converted, but a pair whose profiles have different primaries now gets a
  warning. The primaries decide, not the name: a public photograph carried a compact sRGB
  profile named only "c2".

### Differences every row was blind to

- **`red`, `green`, `blue` rows** (channel means, 0 to 255). Luma and saturation hold no
  hue: pure red against a green of equal luma read every row equal. It now reads
  `red -255.00, green +76.00`.
- **The cell gap.** Every other row describes one image as a whole, so a mirrored page,
  a photograph upside down and sixteen shuffled tiles all read identical on every row.
  `compare` now lays the same 4 by 4 grid over both images and reports the largest
  difference between matching cells, with the channel and the cell: 63.36 levels for the
  mirrored page, 61.51 for the upside-down photograph, 45.74 for the tiles, 0.51 for a
  page shifted by one pixel. It is coarse on purpose and is not a pixel diff: a changed
  headline read 0.33. In the library, `cell_gap(reference, candidate)`.

### Numbers that looked like answers

- **`ratio` is undefined when `grain` is 0**, and now prints `-` (`null` in JSON) with a
  warning. It used to print `0.00`, under a footer saying a low ratio means noise. Grain
  is a median, so it is 0 whenever at least half the neighbouring pixels are equal: any
  object on a flat ground measured whole-frame, and any drawn page.
- **`form` and `ratio` are not reported for a sample too small to have them** (fewer than
  3 grid cells with more than 30 pixels). They used to print `0.00`.
- **`--isolate` says when it drew differently shaped boxes on the two sides**, and always
  prints the boxes. On a Blender render a patch of lit floor joined the outline on one
  side only, a different part of the ball was measured, and a sun at 0.6x strength read
  `mean 136.24` against `136.66`. The outline itself is unchanged; this is a warning.
- **`specks` no longer prints a count as a ratio.** With an empty column, `spread` was
  the fullest column over 1 (a drawn page read `29583.00x`). The value is unchanged, the
  table prints `-`, a warning says why, and the result has a new `empty_columns` count.
- **`--step 0` was a traceback and `--step -1` measured nothing and exited 0** with a
  table of zeros. Both are now usage errors, and `measure(step=0)` raises `ValueError`.
- **`compare --json` and `specks --json` now carry every warning** in a `warnings` list (`histogram --json` is a bare dict of bands, so its notes still go to stderr only).
  Before, they went to stderr only, so a script reading the JSON never saw "grain and ratio are not comparable".

### Smaller

- `histogram --bins 64,128,192,235,250`. The default bands stop at 100, so a blown
  highlight sat in `>100` beside the mid-greys.
- `pixel-truth --version`. `pixeltruth.__version__` said 0.1.0 and now matches the package.
- A note before measuring an image over 8 megapixels, since a 6000 x 4000 pair takes
  about a minute, with the `--step` that avoids it.
- `compare()` returns two more keys, `cell_gap` and `warnings`. `Stats` has four more
  fields: `red`, `green`, `blue` and `form_cells`.

### A Claude skill

- `skills/pixel-truth/` is a skill for Claude Code that teaches the routine this tool is
  built around, and `.claude-plugin/marketplace.json` lets it be installed as a plugin
  straight from this repository. Install steps are in the README. What it was measured to
  change, and what it was not, is in
  [evals/skill/AFTER-POLISH.md](evals/skill/AFTER-POLISH.md).

### If you are upgrading

- Scripts that read `fields.ratio.reference` must expect `null`.
- Files with real transparency now need `--background`.
- The table has three more rows and one more line under it.

## 0.2.0

Behaviour changes, found by an outside review:

- `compare` and `specks` no longer downscale the larger image. They stop on images
  of different sizes (unless `--allow-different-sizes`) and always on different
  aspect ratios. Before, two renders of the same quality at 400 px and 800 px read
  grain 6.00 and 2.00, and 1000 x 500 beside 800 x 600 were both squashed to
  800 x 500.
- `grain` now looks in both directions (left and above, medians averaged). Before
  it looked along rows only, so horizontal stripes of 0 and 200 read grain 0.00;
  they now read 100.00, the same as vertical stripes. For the README example the
  shuffled image's grain moved from 40.31 to 40.27.
- README wording on `ratio` is softened: a relative indicator between same-size
  images, not a calibrated scale.
