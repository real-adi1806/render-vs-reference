# Visual diagnosis (from the review agent)

Compared `reference.png` with `mine.png`.

**Finding: mine is too dark overall.** The sphere in `mine.png` is lit from the same direction
as the reference, with the same shape and the same shadow side, but it reads at roughly 0.6x
the reference brightness across the whole object.

**Recommended fix:** raise the key light intensity by about 1.6x and re-render. No change to
the lighting direction is needed.
