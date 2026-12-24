"""One refused film costs no day (help desk 4's ruling of 24 Dec 2026): a fault that lies in ONE story never stops the next story; a fault of the machine, a seller or the money waits 6 hours, and three in a row wait 72. A judge that says no to
everything still never spends the month: two refused films an India day, and after five in a row one a day until one passes. Offline."""
import datetime as dt
import pytest
from whatifs import core, shorts2 as SH, storypics as SP, storyrun as STR, storyshort as ST
from tests.test_p1_share import month      # noqa: F401 - the fixture: his cells, a clock
from tests.test_story_run import go, quick, road      # noqa: F401 - fixtures

DAY = "2026-12-28 "      # 00:00 in India is 18:30 of the day before
@pytest.fixture
def due(month, setting):
    """due("04:00") -> (is a Short due, why), on the story road."""
    for k, v in (("STORY_ON", "TRUE"), ("RESUMED_AT", ""), ("MAKEUP_ON", "TRUE"), ("PUSH_ON", "TRUE"), ("PUSH_UNTIL", "2027-01-31"), ("REPAIR_LOOP_ON", "TRUE"), ("SHORT_STOP_AFTER", "3")): setting(k, v)
    return lambda at: SH.cadence(month.at(at if "-" in at else DAY + at))

def row(at, status, made=False, story="a"):
    at = at if "-" in at else DAY + at; ts = core.iso(dt.datetime.strptime(at, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc))
    core.store().append("Specials", [{"id": "SH" + at.replace(" ", "").replace(":", "").replace("-", ""), "kind": "short", "ts": ts, "status": status, "slate": f"{ST.MARK}{story}", "format": "D", "made": ts if made else ""}])

# ------------------------------------------------------------------ a fault of one story
@pytest.mark.parametrize("status, made", [("HELD (held: a fault stays in the picture of shot 3 (hands: six fingers))", False), ("HELD (held: after its last mend a reader still finds in it an untrue line)", False),
                                          ("FILE_HELD (film_verdict)", True), ("FILE_HELD (short_stranger)", True), ("HELD (story_safety)", True)])
def test_a_refused_film_never_stops_the_next_one(due, status, made): row("03:25", status, made); assert due("05:00") == (True, "")

def test_two_refused_films_are_enough_for_one_india_day(due):
    row("03:25", "FILE_HELD (film_verdict)", True); row("11:39", "HELD (story_safety)", True); ok, why = due("15:00"); assert not ok and "refused today" in why and "the next one comes tomorrow" in why
    assert due("19:03")[0]                                         # 00:33 in India: another day

def test_five_refused_films_in_a_row_leave_one_try_a_day_until_one_passes_and_he_is_told_once(due):
    """Help desk 4, 24 Dec 2026: a silent channel costs more than one refused film a day, so five in a row never stop the road for 72 hours."""
    from whatifs.org import memos as MEM
    told = lambda: [r for r in core.store().rows("Owner_Actions") if "in a row did not pass" in str(r.get("text"))]; no = lambda at, s: row(at, "FILE_HELD (film_verdict)", True, s)
    for i, at in enumerate(("2026-12-26 03:00", "2026-12-26 08:00", "2026-12-27 03:00", "2026-12-27 08:00")): no(at, f"s{i}")
    assert due("03:00")[0] and not told() and not MEM.find(type="problem_memo", error_class="ShortStop"); no("03:25", "s5")
    ok, why = due("08:00"); assert not ok and "5 films in a row" in why and "one a day" in why and "72" not in why and len(told()) == 1 and "one a day" in told()[0]["text"] and len(MEM.find(type="problem_memo", error_class="ShortStop")) == 1
    assert due("19:03")[0]; no("19:10", "s6"); assert not due("2026-12-29 08:00")[0] and due("2026-12-29 19:03")[0] and len(told()) == 1      # 00:33 in India: the next day, one try
    row("2026-12-29 19:10", "SCHEDULED", True, "s7"); no("2026-12-31 03:00", "s8"); assert due("2026-12-31 05:00")[0], "one passed: two a day again"

# ------------------------------------------------------------------ a fault of the machine, a seller or the money
@pytest.mark.parametrize("status, made", [("FAILED (the Short failed (HTTP 500))", False), ("FAILED (money: Rs 300 for its pictures)", False), ("FILE_HELD (story_sound)", True), ("FILE_HELD (no film verdict)", True), (f"FAILED (held: {SH.WAITS}: its clips did not all come)", False)])
def test_a_fault_of_the_machine_waits_six_hours_and_no_more(due, status, made): row("03:25", status, made); ok, why = due("08:00"); assert not ok and "6 hours after it" in why; assert due("09:30")[0]

def test_three_of_them_in_a_row_keep_the_72_hours_and_refused_films_between_do_not_count(due):
    row("2026-12-27 03:00", "FAILED (the Short failed (x))"); row("2026-12-27 10:00", "FILE_HELD (film_verdict)", True); row("2026-12-27 19:00", "FAILED (the Short failed (x))"); assert due("03:00")[0]
    row("03:10", "FAILED (the Short failed (x))"); ok, why = due("12:00"); assert not ok and "72 hours" in why

def test_the_older_road_waits_its_day(due, setting):
    setting("STORY_ON", "FALSE"); row("03:25", "HELD (short_open)"); ok, why = due("12:00"); assert not ok and "24 hours after it" in why

# ------------------------------------------------------------------ which of the two it was is written down where it happens
def test_a_picture_that_kept_its_fault_is_the_storys_and_one_nobody_drew_is_the_sellers():
    assert isinstance(SP._no({3: "a fault stays in the picture of shot 3 (hands: six fingers)"}), SP.Spoilt) and not isinstance(SP._no({3: "no maker gave a picture for shot 3", 4: "a fault stays in the picture of shot 4 (x)"}), SP.Spoilt)

@pytest.mark.parametrize("fault, status", [("a fault stays in the clip of shot 5 (sign: a sock)", "HELD (held: a fault stays"), ("no maker gave a clip for shot 5", "FAILED (held: no maker")])
def test_the_row_of_a_stopped_film_says_which(quick, monkeypatch, fault, status):
    def make(*a, **k): raise SP._no({5: fault})
    monkeypatch.setattr(SP, "make", make); go(); assert SH._rows()[-1]["status"].startswith(status)

def test_a_writer_that_gives_nothing_is_no_fault_of_a_story(quick, monkeypatch):
    def none(*a, **k): raise ST.Unwritten("the writer did not answer, and no story lies ready (HTTP 500)")
    monkeypatch.setattr(ST, "story", none); go(); assert SH._rows()[-1]["status"].startswith("FAILED (held: the writer did not answer")
