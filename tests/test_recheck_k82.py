"""RECHECK of K82 (the second reading): what K82 changed is also what its twins read. Offline, WI_FAKE=1, no key."""
import os
from whatifs import comicfilm as CF, core
from tests.test_comicfilm import NOW, road, row      # noqa: F401 - the fixtures of the comic film's own road
from tests.test_cover_over_k82 import broken, drawn, no      # noqa: F401


def test_the_card_for_an_upload_by_hand_never_names_the_old_show_that_the_upload_left_out(setting, monkeypatch, tmp_path):
    """setfilm.upload_words is read by send() and by the card for his phone (release._hand_description), byte for byte: K82 took the old show's name out in send() alone."""
    from whatifs import publish as PUB, release as REL, setfilm as SF, setplan as SPL, spinoff as SPO
    setting("COVER_OVER_ON", "TRUE"); went = []
    monkeypatch.setattr(SF, "WORK", str(tmp_path / "set")); monkeypatch.setattr(REL, "WORK", str(tmp_path / "rel")); monkeypatch.setattr(REL, "master", lambda row: ("film.mp4", "x"))
    monkeypatch.setattr(SPO, "_publish_long", lambda path, title, desc, ep, kind="", tags=(), publish_at=None: went.append(desc) or {"yt_id": "v", "status": "PUBLIC"})
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "ST1", "kind": "setfilm", "format": "set", "title": "A Kettle", "status": "MADE", "premise": "From Reality on " + "Trial. A kettle that sings."}])
    SF.send(core.store().rows("Specials")[-1], NOW)
    assert went and not SPL.OLD_NAME.findall(went[0])      # the upload leaves the name out (K82)
    assert SF.upload_words(core.store().rows("Specials")[-1])[0] == went[0]      # ... and the one place both read says the same
    monkeypatch.setattr(PUB, "drive_upload", lambda path, name, **k: ("D1", "https://example.invalid/" + name))
    assert REL._hand_description(core.store().rows("Specials")[-1]).endswith("/D1/view")
    with open(os.path.join(str(tmp_path / "rel"), "ST1", "description_ST1.md"), encoding="utf-8") as f: pasted = f.read()
    assert "kettle that sings" in pasted and not SPL.OLD_NAME.findall(pasted)      # what he pastes on YouTube by hand


def test_a_word_that_only_begins_like_a_dangerous_one_is_no_danger():
    """badsecond.DANGER read "breastplate" as nudity and "brandished" as a brand: such a fault with no second held a paid film for good."""
    from whatifs import badsecond as BAD
    for f in ("the knight's breastplate is drawn twice", "he brandished a sword that has no blade", "at 9 s: a breastplate floats (a look)"): assert not BAD.DANGER.search(f), f
    for f in ("a bare breast", "her breasts are bare", "nudity in the bath", "a real brand logo", "two celebrities", "sexually suggestive", "a famous singer", "the brands on the cans", "a penis-shaped rock", "visible genitalia", "a sexualised pose", "the branding of a drink", "an indecency", "nakedness"): assert BAD.DANGER.search(f), f


def test_a_no_whose_fault_only_sounds_dangerous_goes_out(broken):
    from tests.test_cover_over_k82 import lessons
    broken.verdicts[:] = [no("the knight's breastplate is drawn twice")] * 12; r = CF.run(NOW)
    assert r["ok"], r
    assert any("breastplate" in x for x in lessons()) and broken.drawn_cover == []      # noted: no second to cover, nobody harmed
