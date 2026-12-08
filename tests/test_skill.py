"""The Claude skill in skills/pixel-truth/ must stay installable and true to the tool.

These do not test whether the skill is any good (evals/ does that). They catch the
cheap ways it rots: a broken link, a flag the command line no longer has, a
manifest pointing at nothing, development files left inside the folder that ships.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "pixel-truth"
DOCS = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]

# What Claude Code shows in its skill listing: description is cut off past this.
DESCRIPTION_LIMIT = 1536


def _frontmatter(text: str) -> dict:
    assert text.startswith("---\n"), "the opening --- must be the first line"
    block = text.split("---\n", 2)[1]
    return dict(line.split(": ", 1) for line in block.strip().splitlines())


def test_frontmatter_names_the_skill_and_fits_the_listing():
    meta = _frontmatter((SKILL / "SKILL.md").read_text())
    assert meta["name"] == SKILL.name
    assert 100 < len(meta["description"]) <= DESCRIPTION_LIMIT


def test_description_is_a_safe_plain_yaml_value():
    # An unquoted YAML value breaks on ": " or " #", and a broken description means the skill never loads.
    description = _frontmatter((SKILL / "SKILL.md").read_text())["description"]
    assert ": " not in description and " #" not in description
    assert not description.startswith(("'", '"', "[", "{", ">", "|", "*", "&", "!", "%", "@", "`"))


def test_skill_md_stays_lean():
    assert len((SKILL / "SKILL.md").read_text().splitlines()) < 500


def test_the_folder_that_ships_holds_only_the_skill():
    # dev/ is a gitignored scratch folder that may exist in a working copy.
    names = {p.name for p in SKILL.iterdir()} - {"dev", ".DS_Store"}
    assert names == {"SKILL.md", "references"}
    ignored = (ROOT / ".gitignore").read_text()
    assert "skills/pixel-truth/dev/" in ignored


def test_every_relative_link_resolves():
    for doc in DOCS:
        for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", doc.read_text()):
            if target.startswith(("http://", "https://")):
                continue
            assert (doc.parent / target).exists(), f"{doc.name} links to missing {target}"


def test_every_reference_file_is_linked_from_skill_md():
    text = (SKILL / "SKILL.md").read_text()
    for ref in (SKILL / "references").glob("*.md"):
        assert f"references/{ref.name}" in text, f"{ref.name} is never mentioned in SKILL.md"


def test_every_flag_the_skill_names_exists():
    helps = ""
    for sub in ([], ["compare"], ["histogram"], ["specks"]):
        run = subprocess.run([sys.executable, "-m", "pixeltruth.cli", *sub, "--help"],
                             capture_output=True, text=True, cwd=ROOT)
        assert run.returncode == 0, run.stderr
        helps += run.stdout
    named = set()
    for doc in DOCS:
        named |= set(re.findall(r"(?<![\w-])--[a-z][a-z-]+", doc.read_text()))
    named -= {"--from"}   # uvx's flag, in the install line
    missing = sorted(flag for flag in named if flag not in helps)
    assert not missing, f"the skill names flags the command line does not have: {missing}"


def test_no_dashes_used_as_punctuation():
    for doc in DOCS:
        text = doc.read_text()
        assert "\u2014" not in text and "\u2013" not in text, doc.name
        assert not re.search(r"\w - \w", text), doc.name


def test_marketplace_manifest_points_at_the_skill():
    manifest = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
    assert manifest["name"] and manifest["owner"]["name"]
    (entry,) = manifest["plugins"]
    assert entry["name"] == "pixel-truth"
    assert entry["source"].startswith("./")
    assert (ROOT / entry["source"] / "SKILL.md").exists()
