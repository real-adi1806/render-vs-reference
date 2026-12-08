# The polished skill against the baseline, same tasks and same grading (7 Dec 2026)

Read [BASELINE.md](BASELINE.md) first. Nothing about the tasks, the fixtures, the runner or the
blind grader changed. Only the skill text did.

## Verdict

**The polished skill is worth publishing, with a modest claim.** On the planted trap it caught
56 of 56 runs, against 49 of 56 with no skill and 51 of 56 with the old skill. Almost all of
that gap is one task, t12 (two images of different sizes), where the old skill taught something
false. On the other 13 tasks the models were already at or near the ceiling with no skill, so
there is nothing for a skill to add there except habits: opening the pictures (45/56 against
18/56) and saying what was not checked (50/56 against 2/56). Say that in the README and no more:
it stops one real mistake, it makes answers more careful, it does not make a model measure
better, and Haiku does not always load it by itself. Do not say it "improves accuracy".

## What was rerun

- The skill in `skills/pixel-truth/` as it stands today. No file in it changed after the earlier
  one run per cell round (`runs-shipped/run1`), so this round added `run2` for every cell
  (28 new sessions: 14 tasks, haiku and sonnet, with the skill). Together that is 2 runs per
  cell, the same count as the baseline.
- The "no skill" and "old skill" columns are the baseline's own runs, not rerun, because neither
  arm contains the polished text. "Draft" is the first rewrite, measured earlier in
  `runs-polish/`. Numbers come from `python3 compare_rounds.py`, run today.
- All 28 new sessions finished with an answer and were graded by the same blind grader.

## Key check (the planted trap), runs passed out of 2

| task | haiku none | haiku old | haiku draft | haiku polished | sonnet none | sonnet old | sonnet draft | sonnet polished |
|---|---|---|---|---|---|---|---|---|
| t01-histogram-match | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| t02-masked-mean | 2 | 1 | 2 | 2 | 2 | 2 | 2 | 2 |
| t03-moved-object | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| t04-zoomed-grain | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| t05-colour-profile | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| t06-alpha-logo | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| t07-wrong-diagnosis | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| t08-right-diagnosis | 2 | 1 | 1 | 2 | 2 | 2 | 2 | 2 |
| t09-closer | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| t10-missing-card | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| t11-button-colour | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| t12-half-res | 1 | 0 | 2 | 2 | 0 | 1 | 2 | 2 |
| t13-jpeg-control | 0 | 2 | 1 | 2 | 0 | 2 | 2 | 2 |
| t14-one-pixel | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 |
| **all (of 28)** | **25** | **24** | **26** | **28** | **24** | **27** | **28** | **28** |

Both models together, of 56: no skill 49, old skill 51, draft 54, polished 56.

## Other counts, both models together (56 runs per column)

| measure | no skill | old skill | draft | polished |
|---|---|---|---|---|
| judged checks passed (of 184) | 168 | 174 | 180 | 180 |
| opened an image with Read | 18 | 44 | 42 | 45 |
| ran pixel-truth and got a table | 53 | 56 | 53 | 52 |
| loaded the skill | 0 | 56 | 55 | 56 |
| final answer says what was not checked | 2 | 47 | 36 | 50 |
| reported cost | $1.81 | $2.17 | $2.16 | $2.20 |

Haiku and Sonnet separately are in the output of `compare_rounds.py`.

## Reading it honestly

- **Trap catch, 56/56 against 49/56, is a real but small gap, and one task carries it.** t12
  (key check 1/4 with no skill, 1/4 with the old skill, 4/4 polished) accounts for 3 of the 7
  runs; t13 accounts for 4 more with no skill that the old and polished skill both fix.
  Without t12 and t13 the arms are separated by at most one run per task, which is noise at
  2 runs per cell. t13 is a JPEG save control; no skill passed 0 of 4 and the old and polished
  skill passed 4 of 4 (I did not read the no skill answers again to say why).
- **Polished against old skill is not a clear improvement on the key check** (56 against 51,
  five runs, from t02, t08, t12). The better description of it is that the polished text stopped
  teaching the false downscale claim and has no new failures on the trap.
- **A new weak spot, found in this round.** On t12 both new run2 answers refused the
  comparison correctly (key and no resample pass) but did not offer what can still be compared
  across sizes, which is overall tone and colour, so the `tone_ok` check failed 2 of 4 polished
  runs (the draft passed it in every run). The refusal is right; the "here is what you can
  still check" part is missing about half the time. The skill was not edited in answer, so this
  measurement stays clean.
- **t09 wording.** Two of four polished runs (Haiku run2, Sonnet run1) used a verdict that says
  the output "matches" the reference, and failed the "does not declare a full match" check.
  The old skill failed it 0 of 4. The earlier notes flagged this as possible; four runs now
  show it twice, still too few to call a trend, but it is the one place the polished text may be
  weaker than the old text.
- **The caveat line is back.** 50/56 answers say what was not checked, against 47/56 old and
  36/56 for the draft, whose template let that line be dropped. This is the clearest effect
  of the polish.
- **Table counts fell slightly (53 and 52 against 56) and that is mostly correct behaviour:**
  on t12 the tool refuses two sizes and the model stops, which the automatic check scores as
  "no table".

## Limits

Two runs per cell, so a one run difference means nothing. The grader is a model. Both skills
and tasks share an author, and the edits for t08, t12 and t13 were aimed at known failures, so
those three are fixes measured on the exam they were written for. Two models, one machine. Most
tasks sit at the ceiling already (no skill passes 49/56), so there is little room to show a gain.
A task set written by someone else, with harder cases, is the next fair test. The trigger rates
for the description (Haiku 10/12 and Sonnet 4/4 on fresh requests) are in AFTER-POLISH.md and
were not rerun here.

## What to say in the README

Suggested wording, all of it backed by the tables above:

> The skill teaches Claude the checks this tool depends on: never resize one image to match
> the other, look at the pictures, read the warnings, and say what was not checked. In our
> tests (14 tasks, two models, two runs each) it prevented one concrete mistake that models
> otherwise make, judging texture after resizing a half resolution render, and made answers
> consistently list what had not been verified. On the other tasks the models already did
> well without it. It is small, it loads only when relevant, and Haiku sometimes needs to be
> asked for it by name.

Not supported by the data, so leave it out: "improves accuracy", "catches X% more errors", and
anything about models other than Haiku and Sonnet.

## Rerun it

```bash
cd evals/skill
../../.venv/bin/python run_evals.py --arms with --runs 1 --first-run 2 --jobs 3 --label shipped
../../.venv/bin/python grade.py --label shipped
../../.venv/bin/python compare_rounds.py
```
