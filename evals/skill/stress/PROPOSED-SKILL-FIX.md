# Proposed SKILL.md change (not applied)

Why: in s4 (32-bit float render) three of four runs, including Sonnet with the skill, gave a "brighter" verdict without saying that values above 1.0 were clipped by the 8-bit conversion, so the size of the gap was understated and unlabelled. Separately, in s3 the without arms did not say which frames were unchecked. The skill's float and animated advice sits only in `references/awkward-inputs.md` section 6; SKILL.md never mentions either.

In SKILL.md, in the "Traps, as a checklist" list, after the "Sizes differ" item, add:

```
- [ ] **A float (EXR-style) or animated file.** The tool refuses float files and measures only
      the first frame of an animation, so the refusal or the warning is the finding. Convert or
      export the frame you mean, and say which transform you used (white point, curve) and what it
      clipped: values above 1.0 are lost, so a gap measured after the conversion is a floor, not
      the size of the difference. Name the frames you did not measure.
```
