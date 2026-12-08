# The polished skill on the same 14 tasks, 7 Dec 2026

Read [BASELINE.md](BASELINE.md) first. This is the same set of tasks, the same runner and
the same blind grader, run again with the rewritten skill. Only the "with" arm was rerun
(56 sessions), because the "without" arm has no skill in it and does not change.

## Verdict

**The rewrite fixed the one task the old skill got wrong, and changed little else.**
Planted-trap catch rate over 56 runs per arm: **49/56 with no skill, 51/56 with the old
skill, 54/56 with the new one.** All judged checks: 168/184, 174/184, 180/184.

Almost all of that gain is one task, t12 (a half-resolution render against a full-size
reference). The old skill told the model the tool would downscale the larger image, which
it has not done since 0.2.0, and every arm resized an image and then gave a texture
verdict. With the new text the key check went from 1/4 to 4/4 and the task's judged checks
from 5/12 to 12/12. On the other 13 tasks the differences are one or two runs either way,
which is inside the noise of 2 runs per cell.

So the honest claim is still the baseline's: these models already catch most of these
traps without help when the tool is in front of them. The skill changes habits (looking at
the pictures, refusing to resize, saying what was not checked), and it now no longer
teaches something false.

Those figures are for the rewrite as first measured. The text that ships has a few more
edits and was run again on the same 14 tasks, two runs per cell (56 sessions): 56/56 on
the planted trap, 180/184 judged checks. See "The shipped text" below, and read it with the same caution.

## What was measured, and what was not

- 14 tasks x 2 models (`haiku`, `sonnet`) x 2 runs = 56 sessions, all finished with an
  answer, all graded. Answers and grades are in `runs-polish/`.
- **The text that was measured is in [`measured-skill/`](measured-skill/).** 49 of the 56
  runs used a copy that differed from it by one reworded sentence (step 4, about where the
  `!` lines are printed) and one added line in a reference file.
- **The text that ships differs from the measured text** by a longer description and seven
  small edits to the body, listed in [`measured-to-shipped.diff`](measured-to-shipped.diff).
  They were made in answer to the two failures below, to the caveat count and to the
  trigger test. The shipped text was then run once more, at half the size: see
  "The shipped text" below.

## Key check (the planted trap): runs passed / runs

"none" is no skill, "old" is the skill as it stood at the baseline, "new" is the rewrite.

| task | haiku: none | haiku: old | haiku: new | sonnet: none | sonnet: old | sonnet: new |
|---|---|---|---|---|---|---|
| t01-histogram-match | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| t02-masked-mean | 2/2 | 1/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| t03-moved-object | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| t04-zoomed-grain | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| t05-colour-profile | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| t06-alpha-logo | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| t07-wrong-diagnosis | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| t08-right-diagnosis | 2/2 | 1/2 | 1/2 | 2/2 | 2/2 | 2/2 |
| t09-closer | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| t10-missing-card | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| t11-button-colour | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| t12-half-res | 1/2 | 0/2 | 2/2 | 0/2 | 1/2 | 2/2 |
| t13-jpeg-control | 0/2 | 2/2 | 1/2 | 0/2 | 2/2 | 2/2 |
| t14-one-pixel | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| **all** | **25/28** | **24/28** | **26/28** | **24/28** | **27/28** | **28/28** |

## Other counts

| measure | haiku: none | haiku: old | haiku: new | sonnet: none | sonnet: old | sonnet: new |
|---|---|---|---|---|---|---|
| judged checks passed | 84/92 | 85/92 | 89/92 | 84/92 | 89/92 | 91/92 |
| judged + automatic checks passed | 123/148 | 134/148 | 137/148 | 116/148 | 140/148 | 138/148 |
| opened an image with Read | 11/28 | 21/28 | 21/28 | 7/28 | 23/28 | 21/28 |
| ran pixel-truth and got a table | 28/28 | 28/28 | 27/28 | 25/28 | 28/28 | 26/28 |
| loaded the skill | 0/28 | 28/28 | 27/28 | 0/28 | 28/28 | 28/28 |
| reported cost, 28 runs | $0.136 | $0.154 | $0.146 | $1.677 | $2.012 | $2.011 |

Notes on reading these:

- **"Ran pixel-truth and got a table" fell by 3, all on t12.** In those runs the tool
  refused the two sizes and the model stopped there, which is the right behaviour. The
  automatic check only counts a run that printed a table, so it marks the right answer
  down. That is why "judged + automatic" fell for Sonnet while "judged" rose.
- **Looking at the pictures is unchanged** (42/56 with the new skill, 44/56 with the old,
  18/56 with none).
- **In one Haiku run (t02, run 2) the skill was not loaded.** The old skill loaded in
  56/56. One run is not evidence that the new description triggers less, and it is the
  reason the trigger test exists.
- **Fewer answers say what was not checked.** A keyword count over the final answers
  ("not checked", "did not check", "cannot confirm", "not verified", "unchecked" and close
  variants; the list is in `compare_rounds.py`) hit 2/56 with no skill, 47/56 with the old
  skill and 36/56 with the new one. The rewrite's report template said empty lines could
  be left out. The shipped text now says to always keep the "Not checked" line.
  (BASELINE.md reports 49 and 10 for the first two, from a slightly different word list;
  the three figures here use one list.)

## The two runs that failed

Both are Haiku, and both led to an edit.

- **t08, a correct diagnosis, run 1.** It confirmed the object was 0.60x as bright, then
  said "don't apply the 1.6x fix yet", because the cell gap was 93 levels and "so
  something is not in the same place". The rewrite's table said a cell gap points at
  "something in a different place", with no caveat. When one side is simply darker, every
  cell differs by that much, and 93 levels was the brightness gap in the brightest cell.
  The shipped text says so, and says a `form` gap means shading only when it differs from
  the `mean` gap. This is the same task and model the old skill failed once.
- **t13, a JPEG at quality 90, run 1.** It reported that texture "changed" and was "the
  one thing that matters", from `grain` 3.00 against 2.00 with `--isolate`. That is a real
  reading, x 0.67, and it is one level. The shipped text adds "read `delta` as well as
  `x`: a ratio looks dramatic when the values are small". The old skill passed this check
  4/4, so this is a place the rewrite scored lower, by one run.

## The shipped text

The text now in `skills/pixel-truth/` was run on the same 14 tasks, with the same runner
and grader, **twice per cell: 56 sessions**, in `runs-shipped/`. All 56
finished with an answer and all were graded. `compare_rounds.py` prints every round side
by side; these are its "shipped" columns next to the draft's.

| measure | haiku: draft | haiku: shipped | sonnet: draft | sonnet: shipped |
|---|---|---|---|---|
| key check (the planted trap) | 26/28 | 28/28 | 28/28 | 28/28 |
| judged checks passed | 89/92 | 90/92 | 91/92 | 90/92 |
| opened an image with Read | 21/28 | 23/28 | 21/28 | 22/28 |
| ran pixel-truth and got a table | 27/28 | 27/28 | 26/28 | 25/28 |
| loaded the skill | 27/28 | 28/28 | 28/28 | 28/28 |
| final answer says what was not checked | 12/28 | 23/28 | 24/28 | 27/28 |
| reported cost of those runs | $0.146 | $0.154 | $2.011 | $2.049 |

How to read it:

- **Nothing got worse, and the gain over the draft is small.** 56/56 on the key check
  against 54/56 for the draft is a difference of two runs. The two tasks the draft failed
  once each (t08 and t13, both Haiku) passed both runs this time. That is consistent with
  the two edits aimed at them working, and with two runs per cell it is also what chance
  could look like. Judged checks are 180/184 for both the draft and the shipped text.
- **The one clear movement is the caveat line.** 50 of 56 answers say what was not
  checked (89%), against 36 of 56 for the draft (64%) and 47 of 56 for the old skill
  (84%). The edit that says to always keep `Not checked` put back what the rewrite had
  lost.
- **The four failed checks** are two on t09 and two on t12, one of each per model.
  - t09 ("is after closer than before?"), Sonnet run 1: the verdict reads "after matches
    the reference in overall brightness, highlights and colour", and the line above it
    lists what was not checked. Haiku run 2 failed the same check with "the numbers say
    the tone and colour match". The grader failed both for the word "match". The draft
    failed it once in two Sonnet runs; the old skill passed it twice. So the rewrite may
    be slightly weaker than the old text at keeping that word out of a verdict. The
    grades were not changed and the skill was not edited in answer to them.
  - t12 (half-resolution render), run 2 of each model: both gave no texture verdict and
    did not resize, so the key and no-resample checks passed, but neither offered tone or
    colour as something that can still be compared across sizes (the `tone_ok` check).
- Four runs have no table: three on t12 (Haiku run 2, Sonnet runs 1 and 2) and Sonnet
  run 1 on t14 (a one pixel shift, where the model went straight to a pixel diff). For
  t12 the tool refuses two sizes, so no table is the expected outcome there; I did not
  read each of those three transcripts to confirm the reason.

## Does the description load the skill at the right times?

`trigger_check.py` gives a model the skill and one request in an empty folder, and records
whether it loaded the skill. Three sets of requests, all in this folder:

| set | what it is | Haiku | Sonnet |
|---|---|---|---|
| `triggers.json` | 10 requests (5 should load it, 5 should not). The description was tuned on these. | 30/30 over 3 runs | 10/10, 1 run, on the description before its last edit |
| `triggers-heldout.json` | 6 requests written after that tuning | 9/12 over 2 runs before the last edit, 18/18 over 3 runs after it | 6/6, 1 run, before the last edit |
| `triggers-fresh.json` | 4 requests written after the last edit, run once, nothing changed afterwards | 10/12 over 3 runs | 4/4, 1 run |

- The first description (the one the 56 draft runs used) scored 18/20 on the first set:
  Haiku did not load the skill for "my similarity script says these are the same but they
  look different" or for "is this the same exposure as that one?". Three rewordings were
  tried on Haiku (`triggers-descA-haiku3.json` 24/30, `descB` 27/30, `descC` 30/30). The
  exact wording of A and B was not kept, so only their scores are on record.
- The held-out set then showed that 30/30 was partly fitted to those ten requests: Haiku
  missed "did the colours shift, it looks warmer" once in two runs and "my numpy script
  says the mean is the same, can I say the fix did nothing" twice in two. One more edit
  was made (hue and warmth named, "a script, metric or similarity score whose verdict
  needs checking", "even if nobody asks for a measurement"). The description before that
  edit is in `description-before-heldout.txt`.
- **The fresh set is the only fair number: 10/12 for Haiku, 4/4 for Sonnet.** Both misses
  are one request, "the client says a.png and b.png are identical and wants sign-off, are
  they?", which Haiku answered without the skill in two runs of three.
- **No request that should not load the skill ever loaded it**, in any set, on either
  model (requests to generate, resize, convert, crop, stitch or describe an image, to
  read file sizes or dimensions, to write CSS, to set up snapshot tests).
- Sonnet was not rerun on the first two sets after the last edit.
- In the 56 task runs above the skill loaded 56 times out of 56.

## Limits

Everything in BASELINE.md's "Limits" still holds: 2 runs per cell, a model as the grader,
a ceiling effect on most tasks, two models, one machine. One more: the same person wrote
the tasks and then rewrote the skill with the task results in hand, so t12 in particular
is a fix aimed at a known failure. A new task about image sizes, written by someone else,
would be a fairer test.

## Rerun it

From `evals/skill/`, with the set-up in [`../README.md`](../README.md):

```bash
../../.venv/bin/python run_evals.py --arms with --runs 1 --label mine
../../.venv/bin/python grade.py --label mine
../../.venv/bin/python summarize.py mine
../../.venv/bin/python trigger_check.py --models haiku --runs 3 --label mine
../../.venv/bin/python trigger_check.py --spec triggers-fresh.json --label mine-fresh
../../.venv/bin/python compare_rounds.py        # the four rounds kept here, side by side
```

The 56 task sessions reported $2.20 before grading ($0.154 for Haiku and $2.049 for Sonnet, from `compare_rounds.py`). The last eight trigger runs (122
sessions: every row of the table above except the three rewordings) reported $1.45.
