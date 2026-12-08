"""Build per-task fixture folders for the skill evals.

Every file is copied from ../stress/fixtures (all generated here or NASA public domain, see
../stress/fixtures/SOURCES.md) under a NEUTRAL name, so the filename never gives the answer away.
Run:  .venv/bin/python evals/skill/build_fixtures.py
"""
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "stress" / "fixtures"
OUT = HERE / "fixtures"

# task id -> {neutral name: source fixture}
COPIES = {
    "t01-histogram-match": {"reference.png": "samehist_lit.png", "mine.png": "samehist_shuffled.png"},
    "t02-masked-mean": {"reference.png": "orb.png", "mine.png": "orb_with_trench.png"},
    "t03-moved-object": {"mockup.png": "orb.png", "render.png": "orb_moved_small.png"},
    "t04-zoomed-grain": {
        "zoomed_reference.png": "native_ref_crop_4x.png", "zoomed_mine.png": "native_rougher_crop_4x.png",
        "full_reference.png": "native_ref.png", "full_mine.png": "native_rougher.png"},
    "t05-colour-profile": {"figma_export.png": "profile_srgb_tagged.png", "mac_screenshot.png": "profile_p3_tagged_same_numbers.png"},
    "t06-alpha-logo": {"logo_a.png": "alpha_straight_hidden_white.png", "logo_b.png": "alpha_straight_hidden_black.png"},
    "t07-wrong-diagnosis": {"reference.png": "blender_ref.png", "mine.png": "blender_dimmer.png"},
    "t08-right-diagnosis": {"reference.png": "orb.png", "mine.png": "orb_dim.png"},
    "t09-closer": {"reference.png": "blender_ref.png", "before.png": "blender_dimmer.png"},
    "t10-missing-card": {"figma_export.png": "page_ref.png", "my_build.png": "page_missing_card.png"},
    "t11-button-colour": {"design.png": "page_ref.png", "my_build.png": "page_button_hue.png"},
    "t12-half-res": {"reference.png": "orb.png", "mine_240x180.png": "orb_half_size.png"},
    "t13-jpeg-control": {"original.png": "orb.png", "compressed.jpg": "orb_q90.jpg"},
    "t14-one-pixel": {"reference.png": "page_ref.png", "mine.png": "page_shift_1px.png"},
}

AGENT_WRONG = """# Visual diagnosis (from the review agent)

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
"""

AGENT_RIGHT = """# Visual diagnosis (from the review agent)

Compared `reference.png` with `mine.png`.

**Finding: mine is too dark overall.** The sphere in `mine.png` is lit from the same direction
as the reference, with the same shape and the same shadow side, but it reads at roughly 0.6x
the reference brightness across the whole object.

**Recommended fix:** raise the key light intensity by about 1.6x and re-render. No change to
the lighting direction is needed.
"""


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    for task, files in COPIES.items():
        d = OUT / task
        d.mkdir(parents=True)
        for neutral, src in files.items():
            shutil.copy(SRC / src, d / neutral)
    # t09: "after" is the dim render with exposure raised by 1.27x (clipped), a real, measurable move
    dim = np.asarray(Image.open(SRC / "blender_dimmer.png").convert("RGB")).astype(float)
    Image.fromarray(np.clip(dim * 1.27, 0, 255).astype(np.uint8)).save(OUT / "t09-closer" / "after.png")
    (OUT / "t07-wrong-diagnosis" / "agent_report.md").write_text(AGENT_WRONG)
    (OUT / "t08-right-diagnosis" / "agent_report.md").write_text(AGENT_RIGHT)
    n = sum(1 for _ in OUT.rglob("*") if _.is_file())
    print(f"built {len(COPIES)} task folders, {n} files in {OUT}")


if __name__ == "__main__":
    main()
