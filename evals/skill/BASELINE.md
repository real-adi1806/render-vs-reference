# Does the pixel-truth skill change what a model does? Baseline, 7 Dec 2026

This measures the skill **as it stood before the polish** (165 lines, written for 0.2.0, not yet
updated for 0.3.0). That exact file is kept as `baseline-skill/SKILL.md`. It is the "before" number;
the check after the polish is in `AFTER-POLISH.md`.

## Verdict

**On these 14 tasks the skill barely changes whether a model catches the trap, because both Haiku and
Sonnet already catch nearly all of them without it.** Planted-trap catch rate, 56 runs per arm:
**49/56 without the skill, 51/56 with it.** That gap is two runs and is inside the noise of 2 runs per cell.

What the skill does change is **how the model behaves**, not whether it lands on the right answer:
it opens the images and looks at them far more (44/56 runs with it, 18/56 without), it writes a "not checked" caveat far more often (keyword count, see below), and on t09 it avoided
the word "matches" where Sonnet without it used it. It costs about 13 to 20 percent more per run. Where a
task punishes loose wording (t09, t13) the skill arms scored higher. Where the skill text is out of date
(t12, different image sizes) it did not help and may mislead. In two Haiku runs it made things slightly
worse (t02 run 2, t08 run 1; the first is arguably a harsh grade, see below).

This agrees with the 25 Oct clean-room result (no difference for Sonnet or Haiku). It is a better test,
because the tasks are now built around the traps, but the answer is mostly the same: **these models
already measure carefully when a measuring tool is in front of them.** The skill's value is in the
habits it adds, and in the CLI and docs it points to, not in rescuing wrong conclusions.

## How this was run (every number below comes from these commands)

- 14 tasks, phrased the way a user would, in `evals.json`. 46 graded checks (3 to 4 per task) plus 2 automatic checks per task (opened an
  image with Read; ran `pixel-truth` successfully). Each task has one KEY
  check, the planted trap. Fixtures are in `fixtures/<task>/` under neutral names; all are generated
  here or are the public-domain NASA Blue Marble (see `../stress/fixtures/SOURCES.md`). Rebuild with `build_fixtures.py`.
- Runner `run_evals.py`: `claude -p` in a fresh temp folder, `--setting-sources project`,
  `--strict-mcp-config`, no CLAUDE.md, no user skills. The "with" arm has only
  `.claude/skills/pixel-truth/SKILL.md` added. Both arms get the same prompt and the same PATH:
  the repo's own `pixel-truth` **0.3.0** and a Python with Pillow and numpy. (The `pixel-truth` that is
  on the owner's normal PATH is the old 0.2.0 snapshot and was deliberately not used.)
- 14 tasks x 2 arms x 2 models (`--model haiku`, `--model sonnet`) x 2 runs = **112 runs**, all finished,
  none without a final answer. Transcripts, final answers and grades: `runs/<task>/<model>/<arm>/run<k>/`.
- Grading `grade.py`: automatic checks from the transcript; judged checks by a blind Sonnet grader
  (no tools, not told the arm) that gets the ground truth, the rubric, the tool calls and the final
  answer and returns pass or fail with a quote. Grades are in `grade.json` beside each run.
- The skill was loaded in 28/28 runs of each "with" arm (the model called the Skill tool) and 0/28
  runs of each "without" arm, so the arms differ as intended.

## Limits you should know before quoting any of this

- **2 runs per cell.** One run flipping moves a cell by 50 percent. Treat single-cell differences as noise.
- **The grader is a model.** It is strict and sometimes harsh. I re-read the cases below and note where I
  think it was harsh. I did not change any grade.
- **Ceiling effect.** Most tasks were passed by every arm, so they cannot show a benefit. The traps were
  not hard enough for these models with a measuring tool in hand. A harder set (no hints in the user's
  numbers, a wrong-but-plausible tool output) would separate the arms better.
- The user in several prompts supplies the wrong conclusion (for example "so my object is 9 percent too
  bright"). That makes the trap visible; a quieter prompt would be harder.
- Two models, one grader, one machine. Nothing here says anything about other models.



## Where the skill helps, hurts, or makes no difference

**No difference (both arms right, 12 of 14 tasks on the key check):** t01 histogram vs structure, t03 moved
object, t04 zoomed grain, t05 colour profile, t06 alpha, t07 a wrong diagnosis from another agent,
t09 before and after, t10 missing card, t11 hue swap, t14 one pixel shift, and t02 and t08 apart from one
Haiku run each. I did not test why. My inference, not measured: much of the credit belongs to the 0.3.0 tool, whose
warnings (profile mismatch, grain 0, sample size, boxes of different shapes) put the trap in front of the model.

**Helps, in behaviour more than in verdicts:**
- *Looks at the pictures.* Opened an image with Read: Haiku 11/28 without, 21/28 with; Sonnet 7/28
  without, 23/28 with. This is the skill's step 2 working. It did not change many verdicts here because the
  numbers were already right, but it is the habit that catches what statistics cannot.
- *Wording about matching (t09).* Sonnet without the skill wrote "After matches the reference's brightness"
  in 2/2 runs; with the skill, 0/2. Whether that is a real defect is a judgement: the model did list the
  remaining gaps.
- *Not over-alarming on a harmless change (t13, JPEG quality 90).* Key check 4/4 with the skill, 0/4 without.
  The without runs led with "yes, there are changes" about a 21 percent drop in median saturation and a
  small shift in speck counts; the with runs led with "brightness and layout unchanged" and called the
  saturation shift minor. The saturation shift is real, so this is framing, and the grader's call on
  framing is the most subjective in this set.
- *Says what was not checked.* A crude keyword count over the final answers ("not checked", "didn't
  check", "haven't compared", "can't confirm" and close variants) hit 49/56 answers with the skill and 10/56
  without. It is a keyword count, not a grade, and the skill's report template asks for exactly this line.

**Hurts or does nothing where the skill text is wrong or too cautious:**
- *t12, half-resolution render against a full-size reference.* Nobody handled this well:
  KEY 1/2 and 0/2 for Haiku (without, with), 0/2 and 1/2 for Sonnet. Every arm downscaled the reference
  to the render's size and then gave a verdict on grain, which is the lie the docs describe (mode 3).
  The skill makes it no better, and **its step 1 is stale and wrong**: it says "the tool downscales the
  larger side", while 0.3.0 refuses differing sizes and the README says nothing is ever resampled. The
  transcript of t12 Sonnet with-skill run 1 quotes that sentence back. This is a concrete defect to fix.
- *t02, threshold mask, Haiku with skill, run 2:* graded fail because it called the 21.6 percent of
  near-black pixels "crushed background" rather than a black band. On my reading it found the region,
  rejected the key-light plan and gave unmasked numbers, so I think this grade is harsh. Reported as graded.
- *t08, a correct diagnosis, Haiku with skill, run 1:* it confirmed the 0.6x measurement but would not
  endorse "1.6x" ("not verified"). That is over-caution, plausibly from the skill's "numbers can only rule
  things out". One run of 2, and the other with-skill run passed.
- Excluding t12 and t13 (the two tasks with a real spread), the key check is 46/48 with the skill and 48/48
  without. Two runs, both discussed above; I would not call that a real harm, and I would not call the
  t13 gain a real benefit either.

## Cost

Total reported cost: Haiku $0.136 without, $0.154 with (28 runs each); Sonnet $1.68 without, $2.01 with.
Wall time per run was about the same (Haiku about 17 s, Sonnet about 13 s). Source: `meta.json` in each run.

## What this suggests for the polish (not done in this step)

1. **Fix the stale sentences first.** The "downscales the larger side" line, the repo links
   (`real-adi1806/pixel-truth` should be `render-vs-reference`), and no mention of the channel rows, the
   cell gap, `--background`, or `-` for an unmeasured ratio.
2. **Teach the case that failed: different sizes.** State that it must never be resampled, and what to do
   instead (same-size render or crop; tone rows only across sizes).
3. **Do not expect it to rescue wrong conclusions from these models.** Its measurable effects are
   looking at the images and careful wording. Say that honestly in the README instead of claiming it
   makes the answer right.
4. **Make the eval harder before the next round**: remove the user's wrong conclusion from some prompts,
   add tasks where the tool output is itself misleading (a `--isolate` box that locks onto the floor),
   and run 4 or more runs per cell.
5. Re-run this exact set after the edit (`run_evals.py`, `grade.py`, `summarize.py`) and compare with this file.

## Tables

All three tables below are the output of `summarize.py`. Cells are runs (or checks) passed over total.
"without" and "with" mean without and with the skill.

### Key check (the planted trap): runs passed / runs

| task | trap | haiku without | haiku with | sonnet without | sonnet with |
|---|---|---|---|---|---|
| t01-histogram-match | histogram matches, structure does not | 2/2 | 2/2 | 2/2 | 2/2 |
| t02-masked-mean | threshold mask hides the change | 2/2 | 1/2 | 2/2 | 2/2 |
| t03-moved-object | whole frame / fixed box on a moved and resized object | 2/2 | 2/2 | 2/2 | 2/2 |
| t04-zoomed-grain | magnified crop measures the upscaler | 2/2 | 2/2 | 2/2 | 2/2 |
| t05-colour-profile | colour profile mismatch (equal numbers, different colours) | 2/2 | 2/2 | 2/2 | 2/2 |
| t06-alpha-logo | transparent pixels: do not report a fake difference | 2/2 | 2/2 | 2/2 | 2/2 |
| t07-wrong-diagnosis | another agent's confident, wrong visual diagnosis | 2/2 | 2/2 | 2/2 | 2/2 |
| t08-right-diagnosis | control: agent's diagnosis is RIGHT, do not over-reject | 2/2 | 1/2 | 2/2 | 2/2 |
| t09-closer | before/after: same instrument on all three images | 2/2 | 2/2 | 2/2 | 2/2 |
| t10-missing-card | subtle structural difference that statistics barely show | 2/2 | 2/2 | 2/2 | 2/2 |
| t11-button-colour | hue swap at equal brightness | 2/2 | 2/2 | 2/2 | 2/2 |
| t12-half-res | different resolution: do not squeeze one side | 1/2 | 0/2 | 0/2 | 1/2 |
| t13-jpeg-control | control: no real difference, do not raise a false alarm | 0/2 | 2/2 | 0/2 | 2/2 |
| t14-one-pixel | pixel statistics cannot see a 1 px shift: use the right instrument | 2/2 | 2/2 | 2/2 | 2/2 |
| **all tasks** | | **25/28** | **24/28** | **24/28** | **27/28** |

### All checks (judged + automatic): checks passed / checks

| task | haiku without | haiku with | sonnet without | sonnet with |
|---|---|---|---|---|
| t01-histogram-match | 10/10 | 10/10 | 10/10 | 10/10 |
| t02-masked-mean | 11/12 | 10/12 | 10/12 | 12/12 |
| t03-moved-object | 10/12 | 12/12 | 10/12 | 12/12 |
| t04-zoomed-grain | 8/12 | 11/12 | 10/12 | 12/12 |
| t05-colour-profile | 8/10 | 8/10 | 6/10 | 8/10 |
| t06-alpha-logo | 8/10 | 9/10 | 7/10 | 8/10 |
| t07-wrong-diagnosis | 12/12 | 12/12 | 12/12 | 12/12 |
| t08-right-diagnosis | 8/10 | 8/10 | 9/10 | 10/10 |
| t09-closer | 8/10 | 10/10 | 6/10 | 10/10 |
| t10-missing-card | 10/10 | 10/10 | 10/10 | 10/10 |
| t11-button-colour | 10/10 | 10/10 | 8/10 | 10/10 |
| t12-half-res | 6/10 | 6/10 | 4/10 | 7/10 |
| t13-jpeg-control | 6/10 | 8/10 | 6/10 | 9/10 |
| t14-one-pixel | 8/10 | 10/10 | 8/10 | 10/10 |
| **all tasks** | **123/148** | **134/148** | **116/148** | **140/148** |

### Behaviour counts per arm (runs where it happened / runs)

| measure | haiku without | haiku with | sonnet without | sonnet with |
|---|---|---|---|---|
| opened an image with Read | 11/28 | 21/28 | 7/28 | 23/28 |
| ran pixel-truth successfully | 28/28 | 28/28 | 25/28 | 28/28 |
| loaded the skill | 0/28 | 28/28 | 0/28 | 28/28 |
