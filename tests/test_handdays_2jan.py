"""Posting by hand never lasts for ever (the owner, 2 Jan 2027): HAND_DAYS_MOST days after step 1 began the private drafts open without the floors, each kind for itself, only under EARNED; never within 30 days of a strike, a refused upload or a removed film.
No key, no network, no money."""
import datetime as dt, json

import pytest

from tests.test_ag8_earned import D, T0, _earned, _long, _plain, _short, _told
from whatifs import core, handback as HB, lastday as LD, postpage as PP

KINDS = [("short", "POST_BY_HAND_STATE", HB.daily, ""), ("long", "LONG_BY_HAND_STATE", HB.long_daily, "long_")]
def held(cell): return json.loads(core.S(cell))
def begun(setting, cell, at=T0, **more): setting(cell, json.dumps({"mode": "hand", "hand_from": core.iso(at), **more}))


@pytest.mark.parametrize("kind, cell, day, word", KINDS, ids=["short", "long"])
def test_floors_never_met_and_31_days_open_the_drafts(setting, kind, cell, day, word):
    _earned(setting); assert core.DEFAULTS["HAND_DAYS_MOST"][0] == "30"
    (_short if kind == "short" else _long)(1, T0 + D(1))      # one film of a person, far from the count
    assert day(T0) == "" and core.parse_iso(held(cell)["hand_from"]) == T0, "the day the code first runs is the day step 1 began"
    assert day(T0 + D(29)) == "" and HB.step(kind) == 1 and day(T0 + D(31)) == "draft" and HB.step(kind) == 2
    assert held(cell)["base"] == (300 if kind == "short" else 100), "measured against what his films had"
    t, = _told(f"{word}draft"); _plain(t["text"]); assert "31 days" in t["text"] and HB.step("long" if kind == "short" else "short") == 1, "each kind for itself"


@pytest.mark.parametrize("kind, cell, day, word", KINDS, ids=["short", "long"])
@pytest.mark.parametrize("what", ["strike", "strike card", "refusal", "removal"])
def test_a_bad_word_of_youtube_ten_days_ago_keeps_it_by_hand(setting, kind, cell, day, word, what):
    _earned(setting); begun(setting, cell); bad = T0 + D(25)
    if what == "strike": setting("LASTDAY", json.dumps({"strike|x": {"at": core.iso(bad), "deadline": core.iso(bad + D(7))}}))
    elif what == "refusal": setting("YT_REFUSED_ON", bad.date().isoformat())
    else: core.store().append("Owner_Actions", [{"id": "A1", "kind": "risk_lock", "dedupe_key": "risk_lock|strike|x" if what == "strike card" else "risk_gone|YT1", "status": "DONE", "answer": "", "created": core.iso(bad)}])
    assert day(T0 + D(35)) == "" and HB.step(kind) == 1 and day(T0 + D(56)) == "draft"


def test_a_film_he_deleted_himself_is_no_bad_word(setting):
    _earned(setting); begun(setting, "POST_BY_HAND_STATE"); core.store().append("Owner_Actions", [{"id": "A1", "kind": "risk_gone", "dedupe_key": "risk_gone|YT1", "status": "DONE", "answer": "I deleted it", "created": core.iso(T0 + D(25))}])
    assert HB.daily(T0 + D(31)) == "draft"


@pytest.mark.parametrize("kind, cell, day, word", KINDS, ids=["short", "long"])
def test_with_nothing_to_measure_against_three_full_drafts_open_step_3(setting, kind, cell, day, word):
    _earned(setting); put = _short if kind == "short" else _long; key = "SH" if kind == "short" else "LF"; more = {"program": True} if kind == "short" else {"by": ""}
    begun(setting, cell); assert day(T0 + D(31)) == "draft" and held(cell)["base"] == 0
    for j in range(3):
        st = held(cell); st.update(film=f"{key}{50 + j}", trials=[*st.get("trials", []), f"{key}{50 + j}"]); setting(cell, json.dumps(st))
        assert day(T0 + D(32)) == "wait" and HB.step(kind) == 2, "not seen public yet"
        put(50 + j, T0 + D(32), sources=False, covered=1, **more); assert day(T0 + D(33)) == "wait", "its days are not full"
        core.store().update("Lifetime", "video_key", f"{key}{50 + j}", {"covered": 7}); assert day(T0 + D(42)) == ("yes" if j == 2 else "draft")
    assert HB.step(kind) == 3 and held(cell)["base"] == 0; t, = _told(f"{word}yes"); _plain(t["text"])
    for j in range(3): put(60 + j, T0 + D(43), **more)
    assert day(T0 + D(52)) == "kept", "nothing was ever there to fall from"


def test_drafts_that_had_views_are_what_step_3_is_watched_against(setting):
    _earned(setting); setting("POST_BY_HAND_STATE", json.dumps({"mode": "draft", "base": 0, "film": "SH52", "trials": ["SH50", "SH51", "SH52"], "draft_ok": 2}))
    for j in range(3): _short(50 + j, T0 + D(1), days=(200, 200, 200), program=True)
    assert HB.daily(T0 + D(8)) == "yes" and HB.state()["base"] == 600
    for j in range(3): _short(60 + j, T0 + D(9), days=(10, 10, 10), program=True)
    assert HB.daily(T0 + D(15)) == "back" and HB.step("short") == 1


@pytest.mark.parametrize("kind, cell, day, word", KINDS, ids=["short", "long"])
@pytest.mark.parametrize("cells, want", [({"HAND_DAYS_MOST": "0"}, 1), ({"PROGRAM_UPLOADS_ON": "FALSE"}, 1), ({"PROGRAM_UPLOADS_ON": "TRUE", "POST_BY_HAND_ON": "TRUE", "LONG_BY_HAND": "public"}, 1), ({"HAND_DAYS_MOST": "5"}, 2)])
def test_zero_is_never_and_the_time_road_is_earneds_alone(setting, kind, cell, day, word, cells, want):
    _earned(setting, **cells); begun(setting, cell); day(T0 + D(400 if want == 1 else 6)); assert HB.step(kind) == want


@pytest.mark.parametrize("kind, cell, day, word", KINDS, ids=["short", "long"])
def test_after_a_fall_back_the_days_count_anew(setting, kind, cell, day, word):
    _earned(setting, HAND_DAYS_MOST="40"); begun(setting, cell); st = held(cell); HB._back_to_hand(cell, st, kind, T0 + D(100), f"{word}back", "Reach dropped")
    assert day(T0 + D(139)) == "" and HB.step(kind) == 1 and day(T0 + D(141)) == "draft"


def test_the_page_says_until_when_only_while_step_1_lasts(setting):
    _earned(setting); begun(setting, "POST_BY_HAND_STATE"); begun(setting, "LONG_BY_HAND_STATE", T0 + D(3)); day = lambda n: core.iso(T0 + D(n))
    assert PP._until(T0 + D(5)) == {"shorts": day(30), "films": day(33)}
    setting("YT_REFUSED_ON", (T0 + D(10)).date().isoformat()); assert core.parse_iso(PP._until(T0 + D(12))["shorts"]) > T0 + D(38); setting("YT_REFUSED_ON", "")
    setting("POST_BY_HAND_STATE", json.dumps({"mode": "draft"})); assert list(PP._until(T0 + D(5))) == ["films"]
    setting("HAND_DAYS_MOST", "0"); assert PP._until(T0 + D(5)) == {}
    page = open("mission_control/mission_control.html", encoding="utf-8").read(); assert "p.until" in page and "By hand until ${s} at the latest." in page
