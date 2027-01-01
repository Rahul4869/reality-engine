"""A PAINTED FILM OF JANUARY 2027, in the real condition: Google's doubled prices (googleprices.STEP, counted by the code itself since 1 January 2027, 00:00 UTC) under the live stop of Rs 1,500 a film. Its first
money check, its mend check, the stranger's look and a job killed once: nothing holds it. The older files of these walks keep December's prices and the code's own default of Rs 450; at January's prices some of those films do not fit 450."""
import datetime as dt

import pytest
import time_machine

from tests import test_m14_stranger_mends as M14, test_moneygates_28dec as MG, test_realwalk_28dec as RW
from tests.test_k23_month_money import january_cells
from tests.test_paintfilm_28dec import clean_paint, road      # noqa: F401 (fixtures)
from whatifs import comicfilm as CF, core, models as M

LIVE = "1500"      # the cell COMIC_FILM_MAX_INR of the live Sheet, read on 1 January 2027: never written here as a default, only walked


@pytest.fixture
def january(setting):
    """4 January 2027 by the clock; the walks' own cells, but the stop of a film is the live one."""
    with time_machine.travel(dt.datetime(2027, 1, 4, 6, 0, tzinfo=dt.timezone.utc), tick=True):
        assert M._flash_cells() == (1.5, 7.5) and core.S("PRICE_GEM_TTS_OUT_2027", float) == 18.0
        yield lambda k, v: setting(k, LIVE if k == "COMIC_FILM_MAX_INR" else v)


@pytest.mark.parametrize("sec, adverse, flows", [(500.0, False, False), (525.0, False, False), (525.0, True, False), (525.0, False, True), (525.0, True, True)])
def test_a_film_of_january_passes_every_money_gate(january, monkeypatch, sec, adverse, flows):
    """flows = with January's cells and the steps as they ship (the scenes and their movement are counted in their own tests: test_k23_second_pass, test_k38d_money)."""
    ship = MG._ship
    def cells(setting, painted=True, half=True):
        ship(setting, painted, half)
        if flows:
            january_cells(setting); setting("COMIC_KEEP_INR", "")
            for k in ("PAINT_SHEETS_MAX", "PAINT_FINISH_ON", "SCRIPT_SUPERVISOR_ON", "LOOK_FIRST_ON", "CLICK_KEPT_ON"): setting(k, core.DEFAULTS[k][0])
    monkeypatch.setattr(MG, "_ship", cells)
    row = MG._walk(january, monkeypatch, sec, adverse)
    assert row["held"] is None and core.S("COMIC_FILM_MAX_INR", float) == 1500.0, row
    assert {"the script", "the check", "the mend check", "the door's look"} <= set(row["bought"]) and all(g["sum"] <= g["stop"] + 0.01 for g in row["gates"]), row


@pytest.mark.parametrize("sec, moments", [(500.0, []), (525.0, []), (525.0, M14.FOUR)])
def test_the_strangers_look_of_january_finds_its_room(road, january, monkeypatch, sec, moments):      # noqa: F811
    walk, ends = RW._film_walk, []
    monkeypatch.setattr(RW, "_film_walk", lambda *a, **k: ends.append(walk(*a, paid=[], **k)))      # paid = the walk gives back how it ended, before its own line of December, Rs 450
    M14.test_a_usual_film_on_the_real_road_gets_its_first_look_and_is_never_held(road, january, monkeypatch, sec, moments)      # it asserts that the stranger is asked once
    assert ends == ["film done"] and 0 < CF._had("") <= float(LIVE), (ends, CF._had(""))      # _had is the walk's own count of what was spent


@pytest.mark.parametrize("name, nth", [("sheet points look", 1), ("paint_shots", 4), ("viewer tired", 1), ("beside-hit", 1), ("check", 1), ("door", 1)])
def test_a_film_of_january_killed_once_is_finished(road, january, monkeypatch, name, nth):      # noqa: F811
    monkeypatch.setattr(core, "WORK", road.wd + "_books"); paid = []
    ended = RW._film_walk(road, january, monkeypatch, 525.0, paid=paid, die_at=(name, nth)); assert ended == "film done", (ended, paid)


@pytest.mark.parametrize("short, looks", [(0.5, 0), (-0.5, 1)])
def test_a_film_killed_at_its_check_is_never_held_for_the_money_of_a_look(road, january, monkeypatch, short, looks):      # noqa: F811
    """1 Jan 2027: the job dies in its check, and when it is asked anew the film has Rs `short` too little for the stills and the smallest look that can be read: our own look falls and the door watches
    the film whole; with that little more the smaller look is taken. Until this day the stills were not counted in the look's room, and every such film was held for their Rs 5."""
    from whatifs import comiccheck as CC, comicfilm as CF
    monkeypatch.setattr(core, "WORK", road.wd + "_books"); paid, killed, top, said = [], [], [], []
    sent, stop, out = CF._sent, CF.stop, CF._unlooked
    monkeypatch.setattr(CF, "_sent", lambda p, what: (what == "check" and killed.append(1), sent(p, what))[1])
    def tight(p, after=""):
        if killed and not top and p.get("step") == "check": top.append(CF._had(p["id"]) + CF.rest_inr(p, "check") + CC.stills_inr(first=True) + CC._watch_room_cost(CC.ROOM_MIN_TOK, 525.0) - short)
        return top[0] if top else stop(p, after)
    monkeypatch.setattr(CF, "stop", tight)
    monkeypatch.setattr(CF, "_unlooked", lambda p, x: (out(p, x), said.append((list(p["left_out"]), p["verdict"][1]["digest"])))[0])
    ended = RW._film_walk(road, january, monkeypatch, 525.0, paid=paid, die_at=("check", 1))
    assert ended == "film done" and top and paid.count("check") == looks and paid.count("door") == 1, (ended, top, paid)
    assert ([("own look of its check" in l, d) for l, d in said] == ([] if looks else [(True, "")])) and CF._had("") <= top[0] + 0.01, (said, CF._had(""), top)
