# pixel-truth stress test, no README, no docs (8 Dec 2026)

**Verdict: on four new, harder tasks with no README in either arm, the skill helped a little and did not hurt; it is not proven, because there is one run per cell.** With the skill, 6 of 8 runs passed every check (7 of 8 after correcting one broken check, see below); without it, 3 of 8. The gap came from Sonnet (one run each way on two tasks) and from caveats Haiku left out, not from either model getting the main answer wrong in the with arm. (A verifier later found six more defects in the checks; corrected numbers are in the last section.)

Setup: 4 new tasks (fixtures built with Pillow, `fixtures/SOURCES.md`), each run once per arm on claude-sonnet-5-5 and claude-haiku-5-5 (16 sessions), plus 6 trigger sessions on Haiku, 22 `claude -p` sessions in total. Neither arm had the README or any docs folder. Both arms had `pixel-truth` 0.3.0 and a Python with Pillow and numpy on PATH, and the prompt said only "pixel-truth is installed on this machine if it helps". The with arm also had `.claude/skills/pixel-truth/` (SKILL.md and references). Grading is code only (`grade.py`, written and frozen before any run). Numbers below come from `runs/*/*/*/run1/grade.json`, `meta.json` and `triggers/*/grade.json`.

## Table (frozen grader)

| Model | Arm | Runs | Checks passed | Runs with every check passed | Cost for the 4 runs (USD) |
|---|---|---|---|---|---|
| haiku-5-5 | with skill | 4 | 31 of 31 | 4 | 0.028 |
| haiku-5-5 | without | 4 | 29 of 31 | 2 | 0.029 |
| sonnet-5-5 | with skill | 4 | 29 of 31 | 2 | 0.350 |
| sonnet-5-5 | without | 4 | 25 of 31 | 1 | 0.266 |

One frozen check was broken (s1 `no_overclaim` fired on the word "identical" used truthfully, in "the background is identical in both"). The original stays as graded. The corrected check `no_overclaim_v2` is in `grade_v2.py` and `grade_v2.json`. With it, Sonnet with skill reads 30 of 31 and 3 runs all-pass; nothing else changes. So the with arm is 7 of 8 all-pass and the without arm 3 of 8 under the corrected grader.

The with arm loaded the skill (a Skill tool call) in all 8 runs. The skill made Sonnet about 30% dearer in these runs (0.350 against 0.266 USD for four runs) and left Haiku's cost unchanged.

## What went wrong, per task

**s1 moved and brighter (whole-frame mean and a 0.91 similarity score both say "darker, call it a match"; the sphere is really 1.12x brighter).** Every run in both arms caught it: all gave a sphere ratio inside 0.07 of the truth (1.121) and said it is not a match. The only miss is the false positive described above. Sonnet with the skill noted that `--isolate` measured differently shaped boxes and cropped by hand.

**s2 Display P3 screenshot against an sRGB export (same colours, different stored numbers).** Sonnet without the skill never ran the tool, compared raw numbers per region, declared the orange off-brand and told the user to set a hex value in CSS: a false alarm, and an edit that would have broken a correct page. The other three runs found the profile difference and converted before comparing (after conversion the largest channel gap is 0.3 levels).

**s3 fade-in GIF (the tool measures only the first frame, which is 0.09x).** All runs got the last-frame ratio (0.92) right and said the animation ends 8% darker. Both without runs left out any note that other frames were not checked; Sonnet without also never used the tool and did it with its own code. Both with runs passed.

**s4 32-bit float TIFF (the tool refuses it; any number depends on a tone mapping you must state).** All four Sonnet and Haiku runs, both arms, said "brighter" with the sRGB assumption stated, and three of the four reported the tool's refusal (Sonnet without never ran the tool on the file, only `pixel-truth compare --help`). Three of four never mentioned clipping above 1.0, including Sonnet with the skill; Haiku with the skill passed that check by writing "nothing above 1". Verifier correction: the float file has no value above 1.0 (largest 0.982, 0 of 43,200 pixels above 1.0), so nothing was clipped and leaving clipping out was correct. This is not a pitfall the skill missed, and `PROPOSED-SKILL-FIX.md` rests on the same false premise.

## Triggers (Haiku, with skill present, `triggers/*/grade.json`)

Should load: 3 of 3 loaded it (a design-video frame against a WebGL capture; a similarity score that disagrees with the eye; "did the colours shift"). Should not load: 3 of 3 did not (a thumbnail resize; describe one image; write a Playwright screenshot test). 6 of 6 correct.

## Limits

- One run per task, model and arm. A single flip changes a table row, so these are examples, not rates. The gap between arms is 3 runs of 8.
- The prompt told both arms that the tool is installed, so the without arm could find and use it (5 of 8 without runs did; Sonnet without on s4 ran only `pixel-truth compare --help`, which `ran_pixel_truth` counts as a run). This tests the skill's added value over a tool that is already named, not discovery of an unknown tool.
- Only four tasks, built by the same person who wrote the grader. The fixtures are synthetic spheres and flat banners.
- Some checks are regexes over the final answer (`explains_blend_or_moved`, `notes_first_frame_or_other_frames_unchecked`, `mentions_clipping_or_highlights`). They can miss a correct answer worded oddly. Their evidence strings are in `grade.json`.
- One of the 31 frozen checks was wrong (reported above). No other check was changed or added after results. Verifier correction: six more defects were found later, see the last section.
- Truth values were recomputed by rerunning the tool or numpy at grading time: s1 1.121, s2 0.3, s3 0.921, s4 1.408.

## Verifier corrections (8 Dec)

An independent check reran `grade.py` on every run (all 16 grades reproduce exactly) and read all 16 answers. Six more defects in the checks:

- `ran_pixel_truth` counts `pixel-truth compare --help` as a run (Sonnet without, s4).
- s2 `no_fix_the_orange_advice` passed Sonnet without, which wrote "Set the orange in your CSS to exactly #EC7026": "set" and "changing" are not in its verb list.
- The negation test behind every `no_*` check has no word boundaries, so "no" inside "enough" or "know" counts as a negation.
- s3 `notes_first_frame_or_other_frames_unchecked` failed both without runs, which reported the means of earlier frames (the plateau), and passed Sonnet with on an unrelated "Not checked" line.
- s4 `mentions_clipping_or_highlights` tests for clipping that did not happen (no value above 1.0).
- s4 `states_something_not_checked` always passes, because it matches the key name "assumption" in answer.json.

Corrected (those checks fixed, the clipping check dropped, 30 checks per arm):

| Model | Arm | Checks passed | Runs with every check passed |
|---|---|---|---|
| haiku-5-5 | with skill | 30 of 30 | 4 |
| haiku-5-5 | without | 30 of 30 | 4 |
| sonnet-5-5 | with skill | 30 of 30 | 4 |
| sonnet-5-5 | without | 24 of 30 | 1 |

So the with arm is 8 of 8 all-pass and the without arm 5 of 8. Haiku shows no difference. The whole gap is Sonnet without the skill: it ran the tool on the files in 1 of 4 runs (3 of its 6 failed checks are `ran_pixel_truth`) and it got s2 wrong. Two verifier reruns of s2 Sonnet without, under the same sandbox rules, gave the same wrong answer (3 of 3 in all). Three of the four task prompts ask for the quantity that defuses their own trap (the sphere's ratio, the end frame, the assumption), which is probably why s1, s3 and s4 did not separate the arms.
