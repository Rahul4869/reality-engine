"""STAGE 1 (24 Dec 2026): what eleven simulated days with the stories on showed. Every film of a set is told, a cheap miss costs six hours and not a day, two films are never promised the same hour,
and no line of the old road reaches him while the stories are made. Offline."""
import copy, datetime as dt, inspect
import pytest
from whatifs import caretaker as CT, core, maker as MAKER, notify as NT, push as PU, release as REL, seo as SEO, shorts2 as SH, storycold as COLD, storyrun as STR, storyshort as ST, touches as TO
from whatifs.org import strategy as STRAT

from whatifs.storyshort import cast, first_list      # as they ship: tests/conftest.py gives the older tests the older stories

@pytest.fixture(autouse=True)
def as_shipped(monkeypatch, setting): monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list); [setting(k, core.DEFAULTS[k][0]) for k in ("PUBLIC_GAP_H", "STORY_SLOTS_ET")]

NOW = dt.datetime(2026, 12, 26, 12, 30, tzinfo=dt.timezone.utc); H = lambda n: dt.timedelta(hours=n)
NY = lambda d, h: dt.datetime(2026, 12, d, h + 5, tzinfo=dt.timezone.utc)      # winter time in New York


def test_the_films_of_a_set_are_told_to_the_last_even_when_the_first_three_were_left(monkeypatch):
    monkeypatch.setattr(COLD, "plan", lambda *a, **k: dict(COLD.NONE, left=3)); asked = []
    def write(ep, order, now, *a, **k): asked.append(ep); return copy.deepcopy(ST.first_list()[0]), []
    monkeypatch.setattr(ST, "write", write); one = ST.first_list()[0]; assert one["set"] and ST.story("SHA")["story"]["id"] == one["id"] and not asked      # its long film needs them all
    monkeypatch.setattr(ST, "first_list", lambda: [dict(one, id="alone", set="")]); ST.story("SHB"); assert asked == ["SHB"]      # a story that stands alone waits, as before: the writer opens another way

@pytest.fixture
def due(setting, monkeypatch):
    """The cadence with nothing in its way but its waits."""
    for k, v in (("SPLIT_ON", "FALSE"), ("MAKEUP_ON", "FALSE"), ("PUSH_ON", "FALSE"), ("RESUMED_AT", ""), ("SHORTS_PER_WEEK", "7"), ("SHORTS_PER_MONTH", "30")): setting(k, v)
    def row(sid, why, ago): core.store().append("Specials", [{"id": sid, "kind": "short", "ts": core.iso(NOW - H(ago)), "status": f"HELD (held: {why}", "slate": "story:x"}])
    return row

def test_a_first_picture_nobody_understood_costs_six_hours_and_any_other_miss_a_day(due):
    due("SHM", SH.UNSEEN + ": a tall man)", 5); ok, why = SH.cadence(NOW); assert not ok and "the next try comes 6 hours after it" in why
    assert SH.cadence(NOW + H(1.1))[0]
    due("SHN", "a fault stays in the picture of shot 3)", 5); ok, why = SH.cadence(NOW + H(1.1)); assert not ok and "24 hours after it" in why

def test_three_of_them_in_a_row_still_stop_the_shorts(due, setting, monkeypatch):
    from whatifs.org import repairs as RP
    setting("SHORT_STOP_AFTER", "3"); setting("SHORT_STOP_WAIT_H", "72"); monkeypatch.setattr(RP, "on", lambda *a: True)
    for i, ago in enumerate((30, 20, 10)): due(f"SHM{i}", SH.UNSEEN + ")", ago)
    ok, why = SH.cadence(NOW); assert not ok and "3 Shorts in a row" in why      # a stranger who understands nothing is a fault of ours: no fourth story is written

def test_the_road_says_so_itself():
    assert 'stopped("HELD", SH.UNSEEN + ' in inspect.getsource(STR._run)


# ---------------------------------------------------------------- the hour a film is promised
def _card(sid, at): core.store().append("Owner_Actions", [{"id": "A" + sid, "kind": "special_ready", "episode_id": sid, "status": "OPEN", "expires_at": core.iso(at)}])

def test_two_films_are_never_promised_the_same_hour_nor_hours_too_near():
    assert STR.slot(NOW) == NY(26, 9); _card("SH1", NY(26, 9)); assert STR.slot(NOW) == NY(26, 13)
    _card("SH2", NY(26, 13)); assert STR.slot(NOW) == NY(26, 18); _card("SH3", NY(26, 18)); assert STR.slot(NOW) == NY(27, 9)      # 21 is three hours after 18: they must be four apart

def test_a_card_he_answered_holds_no_hour():
    _card("SH1", NY(26, 13)); core.store().update("Owner_Actions", "id", "ASH1", {"status": "ANSWERED"}); assert STR.slot(NOW + H(3)) == NY(26, 13)

def test_the_public_films_are_read_where_the_door_reads_them(monkeypatch):
    monkeypatch.setattr(REL, "public_times", lambda sid="": [NY(26, 11)]); assert STR.slot(NOW + H(3)) == NY(26, 18)
    def away(sid=""): raise RuntimeError("the Sheet is away")
    monkeypatch.setattr(REL, "public_times", away); assert STR.slot(NOW + H(3)) == NY(26, 13)      # unread: the next hour, and the door itself keeps the distance


# ---------------------------------------------------------------- lines of the old road
def test_no_list_of_old_topics_is_put_to_him_while_every_short_is_a_story(setting, monkeypatch):
    asked = []; monkeypatch.setattr(TO, "candidates", lambda n=None: asked.append(1) or []); setting("WEEK_PICK_ON", "TRUE"); setting("WEEK_PICK_WEEK", "")
    setting("STORY_ON", "TRUE"); assert TO.week_pick(NOW) is None and not asked; setting("STORY_ON", "FALSE"); TO.week_pick(NOW); assert asked

def test_no_last_words_are_asked_for_a_story():
    ST.keep(ST.first_list()[0], "SHT"); n = lambda: len([r for r in core.store().rows("Owner_Actions") if r.get("kind") == "maker_line"])
    MAKER.ask("SHT", "x"); assert n() == 0; MAKER.ask("SHOLD", "x"); assert n() == 1

def test_the_months_number_is_left_to_the_push_while_it_runs(setting, monkeypatch):
    setting("SHORTS_PER_MONTH", "12"); setting("SHORTS_PER_WEEK", "3"); monkeypatch.setattr(PU, "on", lambda now=None: True); t = STRAT._split_target(NOW)
    assert (t["SHORTS_PER_MONTH"]["target"], t["SHORTS_PER_WEEK"]["target"]) == ("12", "3") and "push" in t["SHORTS_PER_MONTH"]["why"]

def test_the_yearly_look_is_not_sent_twice_around_new_year(setting):
    setting("PAUSED", "FALSE"); setting("TWO_SCREENS_ON", "TRUE"); setting("YEARLY_LOOK_YEAR", ""); n = lambda: len([r for r in core.store().rows("Owner_Actions") if r.get("kind") == "yearly_look"])
    CT.yearly_look(dt.datetime(2026, 12, 26, 5, tzinfo=dt.timezone.utc)); assert n() == 0; CT.yearly_look(dt.datetime(2027, 1, 2, 5, tzinfo=dt.timezone.utc)); assert n() == 1

def test_words_nobody_looks_for_are_no_hashtag():
    for st in ST.first_list(): ST.keep(st, "SH" + st["id"])
    tall, minds = (SEO.story_words({"id": "SH" + k, "title": "x"}) for k in ("hundred-feet-tall", "read-minds")); assert tall[0] == "giant" and "feet tall" not in tall and minds == ["read minds", "read her mind"]
