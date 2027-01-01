"""Item 1309 (24 Dec 2026): nothing of the old show that asks (its spoken lines, its chip, its jury, its footer) gets into a story film, whatever its cells say. What a story itself asks is the trial of tests/test_ask_24dec.py. The real road with its making stood in: no key, no network, no money."""
import glob, os, re
import pytest
from whatifs import core, cta as CTA, ladder as LAD, overlay as OV, release as REL, shorts2 as SH
from tests import test_story_run as TR
from tests.test_story_run import quick, road      # noqa: F401 - fixtures

OLD_SHOW = re.compile(r"subscrib|\bjury\b|\bVale\b|\bGrimm\b|\bNana Rosa\b|\bnewsletter\b", re.I)

@pytest.mark.parametrize("cell", ["TRUE", "FALSE"])
def test_no_line_no_chip_and_no_voice_of_the_old_show_gets_into_a_story(quick, monkeypatch, setting, cell):
    used = []
    for k in ("CTA_ON", "CTA_CHIP_ON", "CTA_DESC_ON", "CTA_JURY_ON", "ENDINGS_ON"): setting(k, cell)
    for m, f in ((CTA, "ensure"), (CTA, "description_footer"), (OV, "CtaChip")): monkeypatch.setattr(m, f, lambda *a, f=f, **k: used.append(f))
    r = SH.run(force=True, now=TR.NOW); assert r["ok"], r
    s = next(x for x in core.store().rows("Specials") if x["id"] == r["id"]); tx = REL.texts(s); yt = tx["youtube"]["description"].splitlines()
    words = [s["script"], s["title"], *yt, tx["instagram"]["caption"], tx["facebook"]["description"], LAD.own_text(dict(LAD.row(r["id"]), hook="story"))]
    assert used == [] and s["script"].strip() and [l for w in words for l in w.splitlines() if OLD_SHOW.search(l)] == []
    assert yt[-1].startswith("#") and not any(x.startswith("Original story") for x in yt) and yt[0].strip() and not yt[0].startswith("#")      # 2 Jan 2027: its own words first, its hashtags last, no line that stands under every upload

def test_no_part_of_the_story_road_knows_the_old_shows_asks():
    """The long film of a set is not made by code yet: whoever builds it on these parts takes none of them along."""
    here = os.path.dirname(core.__file__); parts = glob.glob(os.path.join(here, "story*.py")) + [os.path.join(here, f) for f in ("release.py", "ladder.py", "seo.py")]; assert len(parts) > 15
    for p in parts:
        with open(p, encoding="utf-8") as f: src = f.read()
        assert not re.search(r"CTA_|CtaChip|\bimport\b[^\n]*\b(?:cta|room|engage)\b", src), p
