"""JOB K24, second pass (30 Dec 2026): what would still be off for the viewer on the switch-on day. All offline, WI_FAKE=1, the shipped money cells."""
import pytest

from whatifs import comicfilm as CF, core, paintfilm as PF
from tests import test_flowplan_30dec as TF

SPENT = 150.0      # a paper written ahead on paid Claude (about Rs 75) and the usual voices (about Rs 74): what a film has spent when its sheets are asked


@pytest.fixture
def shipped(setting, monkeypatch):
    """The money cells as they ship: the film's stop and the most sheets."""
    for k in ("COMIC_FILM_MAX_INR", "PAINT_SHEETS_MAX"): setting(k, core.DEFAULTS[k][0])
    setting("PAINTED_ON", "TRUE")
    return setting


def test_a_painted_film_is_not_held_before_it_begins_for_sheets_it_need_not_have(shipped, monkeypatch):
    monkeypatch.setattr(CF, "_had", lambda fid: 0.0); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    from whatifs import governor as G
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    p = {"id": "K24B", "stock": True, "ahead": True, "plan": {}}
    CF._pays(p, "the script", 0.0, "script")      # before the mend: Held, "Rs 505 are still to come; Rs 450 is the most" - no painted film was ever made
    assert CF.SHEETS_LEAST <= p["flags"]["sheets"] < int(core.DEFAULTS["PAINT_SHEETS_MAX"][0])
    assert CF.rest_inr(p, "script") <= float(core.DEFAULTS["COMIC_FILM_MAX_INR"][0])


def test_the_flowing_scenes_are_directed_at_the_shipped_money(tmp_path, monkeypatch, shipped):
    asked = []
    def ask(role, prompt, step="", **k): asked.append(step); return TF.answer(prompt)
    p, script, v, wd, bought = TF.film(tmp_path, monkeypatch, shipped, ask)
    monkeypatch.setattr(CF, "_had", lambda fid: SPENT)
    got = PF.prepare(p, script, v, wd)      # before the mend: its director was refused for money that only all twenty sheets would take, and the film waited for ever
    assert asked[0] == "paint_shots" and got["painted"].get("flow") and bought


def test_the_painter_is_asked_for_as_many_sheets_as_the_film_carries(tmp_path, monkeypatch, shipped):
    told = []
    def ask(role, prompt, step="", system="", **k):
        told.append((step, system)); raise TF.CW.Held("enough")
    p, script, v, wd, _b = TF.film(tmp_path, monkeypatch, shipped, ask); shipped("PAINT_FLOW_ON", "FALSE")
    monkeypatch.setattr(CF, "_had", lambda fid: SPENT)
    with pytest.raises(CF.Waits): PF.prepare(p, script, v, wd)      # the fake painter answers nothing: the film waits, as before
    assert told and told[0][0] == "paint_sheets"      # before the mend: never asked, "Rs 381 still to come at usual"
    n = PF.sheets_carried(p)
    assert CF.SHEETS_LEAST <= n < int(core.DEFAULTS["PAINT_SHEETS_MAX"][0]) and f"At most {n} sheets." in told[0][1]
    purse = None
    from whatifs import paintplan as PP
    with PP.carried(n): purse = PF._sheet_purse(p)
    assert SPENT + purse.all_usual <= purse.stop
    assert PP._max() == int(core.DEFAULTS["PAINT_SHEETS_MAX"][0])      # the cell stands as it is for the next film


def test_the_long_films_writer_still_hears_of_the_newest_long_hits(setting):
    from whatifs import craft as CR, longlearn as LL
    setting("STORY_ON", "TRUE"); setting("TECHNIQUE_RESEARCH_ON", "TRUE"); setting("CARDS_TO_WRITER_ON", "FALSE")      # pin moved BY DESIGN, 31 Dec (C1-4): with the cell on the cards are filed for the films' writer
    CR.research_techniques()      # the first pass stopped all of it, and with it the free filing of other channels' long hits
    said = " ".join(LL._outside(None))
    assert "THE NEWEST LONG HITS OF OTHERS" in said and "Jupiter" in said
    assert not core.store().rows("Technique_Library")      # the cards of the older writers are still not bought


def test_the_first_fresh_paper_is_written_and_not_refused_for_the_second_sum(shipped, monkeypatch, tmp_path):
    """Switch-on day: no paper lies in stock. The film is refused once for being due at once, goes on at half price, and then it must begin."""
    from whatifs import governor as G, setfilm as SF
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(SF, "_back", lambda p, wd: set()); monkeypatch.setattr(SF, "_clock", lambda *a, **k: None)
    wrote = []
    class Written(Exception): pass
    def write(*a, **k): wrote.append(1); raise Written()
    monkeypatch.setattr(CF, "_write", write)
    p = {"id": "K24F", "title": "What If You Held Rain", "plan": {}, "step": "script", "ahead": True, "half_only": True}
    with pytest.raises(Written): CF.make(p, str(tmp_path), core.parse_iso("2026-12-31T09:00:00Z"))      # before the mend: Held, "realistic writing Rs 75 + necessary rest"
    assert wrote == [1] and p["flags"]["sheets"] >= CF.SHEETS_LEAST


def test_the_self_check_files_no_fault_for_marks_a_painted_film_never_carries(setting, monkeypatch, tmp_path):
    """A case to the Repair Bot asks it to "mend" the film's code: none may be filed for the old sound bed, nor for captions that went up."""
    import json
    from whatifs import decided as D
    for k, v in (("PAINTED_ON", "TRUE"), ("SOUND_WORLDS_ON", "TRUE")): setting(k, v)
    mon = core.parse_iso("2027-01-04T09:00:00Z")
    for fid in ("SC0", "SC1"):
        core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "ts": core.iso(mon), "status": "POSTED", "yt_id": "yt" + fid, "checks": "pass"}])
        core.store().append("Stories", [{"ts": core.iso(mon), "kind": "comicrec", "id": fid, "json": json.dumps({"drawer": "painted"})}])
    crash = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(crash))
    D.weekly(mon); D.weekly(core.parse_iso("2027-01-11T09:00:00Z"))
    text = crash.read_text() if crash.exists() else ""
    assert "SOUND_WORLDS_ON" not in text and "FILM_CAPTIONS" not in text, text
    assert D.answers(mon)["FILM_CAPTIONS"] == D.THERE
    core.store().update("Specials", "id", "SC1", {"checks": "pass | its captions did not upload to YouTube"})
    assert D.answers(mon)["FILM_CAPTIONS"] == D.NOT_THERE      # where they really are missing it still says so


def test_the_sheets_leave_the_shorts_own_look_in_the_films_money(shipped, monkeypatch):
    """A painted film's Short is shot from the film's money: with all of it in sheets its views would stand still, and no Short goes out."""
    from whatifs import paintalive as PA
    shipped("PAINT_ALIVE_ON", "TRUE"); p = {"id": "K24S", "plan": {}}
    monkeypatch.setattr(CF, "_had", lambda fid: SPENT / 2)      # 1 Jan 2027: a look is counted at its measured size, and with Rs 150 spent this older road (no flow) is at the least of its sheets already
    monkeypatch.setattr(PA, "looks_inr", lambda *a, **k: 0.0); free = PF.sheets_carried(p)
    monkeypatch.setattr(PA, "looks_inr", lambda *a, **k: 40.0)      # its look made dear: the sheets must give way to it
    assert CF.SHEETS_LEAST < free and PF.sheets_carried(p) < free
