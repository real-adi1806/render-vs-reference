# The eight ways a pixel measurement lied

Each of these gave a confident, precise, wrong answer. The first five were met on real
work. The last three came from running pixel-truth over 75 awkward cases and reading
where the tool itself was wrong. They share one shape: **something other than the object
was measured**, or a number was printed that was not a measurement.

The full write-ups, with what each one cost, are in
[docs/FAILURE-MODES.md](https://github.com/real-adi1806/render-vs-reference/blob/main/docs/FAILURE-MODES.md).
The numbers below are quoted from there.

The rule underneath all of them:

> One instrument, both sides, same arguments, native resolution, sample size printed.

## 1. A fixed box on a moving object

- **Tell.** The same element on the same build measures very differently in two captures
  (mean 86.4 in one crop, 157.9 in another).
- **Why.** Anything that moves or scales fills a different share of a fixed rectangle. The
  rest is background, so the statistic is a blend whose ratio changes every frame.
- **Fix.** `--isolate`, or crop to the object on both sides by the same rule. Then check
  the two measured boxes have the same shape.

## 2. A threshold mask hides the change you just made

- **Tell.** After you darken something, the sample shrinks and the masked average goes up
  (12,554 pixels became 11,034, and every number "got worse").
- **Why.** The mask was "pixels brighter than 14". Darkening pushed pixels below the line
  and out of the sample. The survivors were the brighter ones.
- **Fix.** Print `n` beside every statistic and treat a change in it as a red flag. Run
  `pixel-truth histogram` on both images, which counts every pixel. In that case the
  unmasked histogram showed the real defect was somewhere else entirely: a near-black band
  behind the object (15.8% of pixels below 10, against 0.0% in the reference).

## 3. A magnified crop measures the upscaling

- **Tell.** Two textures that look different "match" on grain once zoomed (1.07 against
  1.00 at 4x; 3.64 against 2.50 at native size, 46% apart).
- **Why.** Grain compares neighbouring pixels. In an enlarged image the neighbours are
  interpolations of one source pixel, so the number describes the resampler.
- **Fix.** Measure at native resolution. If the two sides are different sizes, resample
  neither: render or crop both to one size. See awkward-inputs.md, section 1.

## 4. Two scales wearing one name

- **Tell.** An "L*" value above 100 (a `p90` of 105.0, which was luma on 0 to 255 being
  compared with real L* figures).
- **Fix.** Name the scale wherever a number appears. pixel-truth is luma, 0 to 255,
  throughout. If you need L*, convert explicitly and rename.

## 5. A diagnosis you were handed

- **Tell.** Someone else's analysis arrives with a confident cause and an expensive
  prescription ("the shading is inverted; bisect the lighting code").
- **Why it went wrong once.** The analysis had measured frames in which the object sat
  behind frosted glass. Measuring the source directly took ten minutes and showed the
  shading was correct at every stage.
- **Fix.** Test the premise yourself before following the prescription. This cuts both
  ways: if your measurement agrees with the diagnosis, say it is confirmed and stop.

## 6. The file was not read the way it is shown

- **Tell.** Two files that are identical on screen measure very differently (mean 220.86
  against 50.31), or a normal image reads all white or all black.
- **Why.** Transparent pixels still store a hidden colour. A 16-bit file was clipped
  instead of scaled (mean 255.00 on every row). A float file was clipped to black. A
  photo stored sideways was measured sideways. Two files with different colour profiles
  read identical and were different colours on screen.
- **Fix.** pixel-truth 0.3.0 handles each of these out loud: `--background` for
  transparency, EXIF rotation applied, 16-bit scaled, float refused, differing profiles
  warned. In your own code, decode the file the way a viewer does before measuring.

## 7. A whole-image statistic cannot see where anything is

- **Tell.** Every row reads `delta +0.00`, and the pictures are plainly different: a page
  and its mirror image, a photo upside down, a picture cut into shuffled tiles. A button
  changed from blue to red moved `mean` by 0.05.
- **Why.** Mean, percentiles, saturation, grain, form and ratio do not change when large
  pieces move, and luma and saturation hold no hue.
- **Fix.** Read the `red`, `green`, `blue` rows and the cell gap under the table (63.36
  for the mirrored page, 37.59 for the button). And look. The cell gap still cannot see
  anything much smaller than a cell: a reworded headline read 0.33.

## 8. A zero that meant "not measured"

- **Tell.** `ratio 0.00` or `grain 0.00` on an image that plainly has texture.
- **Why.** Grain is a median. On a frame where more than half the neighbouring pixels are
  identical background it is exactly 0, whatever the object's surface is doing.
- **Fix.** pixel-truth 0.3.0 prints `-` (`null` in JSON) for a value it could not measure,
  with a warning. Measure the object, not the frame: `--isolate` or a crop. In your own
  code, never let "could not measure" share a spelling with a real reading.
