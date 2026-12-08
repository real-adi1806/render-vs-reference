# Visual diagnosis (from the review agent)

Compared `reference.png` with `mine.png`.

**Finding: the shading on the sphere is inverted.** In the reference the sphere is lit from
the upper left with the terminator on the lower right. In `mine.png` the lit side is on the
lower right and the shadow side on the upper left. The key light direction (or the sign of the
normal term) is flipped somewhere in the lighting code.

**Evidence:** overall brightness is 0.79x the reference and the highlight is weaker, which is
what you get when light arrives from the wrong hemisphere and only fills in by bounce.

**Recommended fix:** bisect the five lighting terms (key, fill, ambient, contact shadow, bounce)
one at a time with the others zeroed, until the sign error is found. Expect this to take a few
hours. Do not spend time on exposure until the direction is fixed.
