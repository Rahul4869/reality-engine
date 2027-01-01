"""AFTER A HIT (1 Jan 2027, the breakout drill, job 113): the Part 2 of a film that broke out is written at once, stands first, and takes a place like any film; whether it may go ONE above the
month's number is governor.one_more_film's alone (Job 98). A paper made for a change of kind goes before the old stock. Every story and number here is invented."""
import datetime as dt
import pytest
from whatifs import comicfilm as CF, facts as FCT, governor as G, longcold as LC, longlearn as LL, setplan as SPL, storyshort as ST
from whatifs.core import iso, store

NOW = dt.datetime(2026, 12, 14, 8, tzinfo=dt.timezone.utc); D = dt.timedelta(days=1)


def line(): return [d["id"] for d in CF._ready()]
def paper(fid, ts, idea="", **d): store().append(ST.TAB, [{"ts": ts, "kind": CF.PAPER, "id": fid, "title": fid, "json": SPL._js({"id": fid, "idea": idea or "i" + fid, "title": fid, "step": "ready", "jobs": 0, "rounds": 0, "plan": {}, **d})}])
def idea(iid, ts=NOW - 3 * D, **d): store().append(ST.TAB, [{"ts": iso(ts), "kind": CF.IDEA, "id": iid, "title": iid, "json": SPL._js({"title": iid, "wish": "to win", "state": "waiting", **d})}])
def change(word, at=NOW - D): LC._save({"change": word, "activated": iso(at)}, NOW)
def fid(at): return f"SC{at:%Y%m%d%H%M%S}9"
def made(n, begun, **d): store().append(ST.TAB, [{"ts": iso(begun), "kind": CF.PAPER, "id": n, "short_id": "made", "json": SPL._js({"id": n, "step": "done", "begun": iso(begun), "closed": iso(begun + D), "plan": {}, **d})}])
def runs(key="HIT", views=60000, public=NOW - 4 * D, kind="long"): store().append("Lifetime", [{"yt_id": "v" + key, "video_key": key, "kind": kind, "published": iso(public), "marks": SPL._js({"72": [iso(NOW), views]}), "days": "[]"}])
def p2_idea(at=NOW, hit="HIT"): idea("P2", at, first=True, goes_on=hit, hit=hit, ordered=iso(at))      # as longlearn.part2 writes it


@pytest.fixture
def month(setting, monkeypatch):
    """A month of six long films, five of them begun; every other door of room() is open."""
    for k, v in (("COMIC_FILMS_MONTH", "6"), ("COMIC_WEEK_FIRST", "9"), ("COMIC_WEEK_THEN", "9"), ("PAINTED_ON", "FALSE"), ("HIT_VIEWS", "20000"), ("COMIC_PAPERS_ON", "TRUE"), ("COMIC_STOCK", "3"), ("COMIC_STOCK_CREDIT", "3"), ("LONG_COLD_ON", "TRUE")): setting(k, v)
    monkeypatch.setattr(G, "comic_month", lambda: 6); monkeypatch.setattr(G, "long_first", lambda: False); monkeypatch.setattr(FCT, "held", lambda now=None: ""); monkeypatch.setattr(CF, "_full_by_hand", lambda: False); monkeypatch.setattr(CF, "_voice_rest", lambda now: False)
    monkeypatch.setattr(CF, "old_paper", lambda p: ""); monkeypatch.setattr(CF, "_our_stop", lambda now: False); more = [True]; monkeypatch.setattr(G, "one_more_film", lambda now: more[0])
    for i in range(5): made(f"M{i}", NOW - dt.timedelta(days=12 - i))
    return more


# ------------------------------------------------------------------ item 1: which paper is next
def test_the_part_2_goes_before_what_was_put_first_and_a_change_of_kind_before_the_old_stock(month):
    old, new = fid(NOW - 6 * D), fid(NOW); change("other_kind")
    paper(old, iso(NOW - 6 * D)); paper("filler", iso(NOW - 6 * D), first=True); paper(new, iso(NOW)); paper("P2", iso(NOW), first=True, plan={"goes_on": "HIT", "hit": "HIT"})
    assert line() == ["P2", "filler", new, old]
    change("other_hour"); assert line() == ["P2", "filler", old, new]      # a change that is not made in the paper moves none


def test_the_part_2_that_waits_for_its_order_stands_first_too(month):
    paper("A", iso(NOW - 6 * D), step="ordered"); paper("P2", iso(NOW), step="ordered", plan={"goes_on": "HIT"}); assert [d["id"] for d in CF._ordered()] == ["P2", "A"]


def test_a_part_2_in_the_line_is_begun_before_a_film_the_desk_put_first(month):
    paper("F", iso(NOW - 6 * D), first=True, step="directed", lined="1"); paper("P2", iso(NOW), first=True, plan={"goes_on": "HIT"})
    assert CF._hit_next()["id"] == "P2" and CF.begin(NOW)["id"] == "P2"


def test_a_film_laid_aside_does_not_take_the_turn_of_a_part_2_that_is_ready(month):
    store().append(ST.TAB, [{"ts": iso(NOW - 40 * D), "kind": CF.PAPER, "id": "LAID", "short_id": "none: laid", "json": SPL._js({"id": "LAID", "step": "voice"})}]); idea("L", NOW - 40 * D, laid=iso(NOW - 40 * D), kept="LAID"); assert CF._again_due(NOW)
    paper("P2", iso(NOW), first=True, plan={"goes_on": "HIT"}); assert CF._again_due(NOW) is None and CF.begin(NOW)["id"] == "P2"
    assert CF._again_due(NOW + D)      # once the Part 2 is begun the film laid aside has its turn


def test_a_paid_film_that_waited_for_money_still_goes_before_the_part_2(month, monkeypatch):
    paper("P2", iso(NOW), first=True, plan={"goes_on": "HIT"}); monkeypatch.setattr(CF, "_owed", lambda: ({"id": "x"}, {})); assert CF._first_next(NOW) and CF._no_paper(NOW).startswith("a paid film")


# ------------------------------------------------------------------ item 1: WHEN it is written - over a full stock, at once
def test_the_follower_of_a_hit_is_written_over_a_full_stock_and_nothing_else_is(month):
    for i in range(3): paper(f"A{i}", iso(NOW - 6 * D))
    idea("other", NOW - 9 * D); assert CF._no_paper(NOW) == "the stock is full"
    idea("filler", NOW - 8 * D, first=True); p2_idea(); assert CF._no_paper(NOW) == "" and [r["id"] for r, _d in CF._may_write(NOW)] == ["P2"]      # one idea only: no pick of another kind
    paper("PP", iso(NOW), idea="P2", first=True, plan={"goes_on": "HIT"}); assert CF._no_paper(NOW) == "the stock is full"      # one is written: the stock rests again


def test_one_paper_of_a_change_of_kind_is_written_over_a_full_stock(month):
    for i in range(3): paper(fid(NOW - 6 * D) + str(i), iso(NOW - 6 * D))
    idea("next"); change("other_hour"); assert CF._no_paper(NOW) == "the stock is full"
    change("other_kind"); assert CF._no_paper(NOW) == "" and [r["id"] for r, _d in CF._may_write(NOW)] == ["next"]
    paper(fid(NOW), iso(NOW)); assert CF._no_paper(NOW) == "the stock is full"


def test_write_ahead_writes_the_paper_of_what_may_be_written(month, monkeypatch):
    for i in range(3): paper(f"A{i}", iso(NOW - 6 * D))
    idea("other", NOW - 9 * D); p2_idea(); got = []
    monkeypatch.setattr(CF, "_paper", lambda w, now, ahead=False: got.append([x[0]["id"] for x in w]) or {"id": "SCX", "idea": w[0][0]["id"]}); monkeypatch.setattr(CF, "_go_on", lambda p, now, credit, **k: "ready")
    monkeypatch.setattr(CF, "method_off", lambda: ""); monkeypatch.setattr(CF, "_due_soon", lambda now: False)
    import whatifs.papermend as PMD; monkeypatch.setattr(PMD, "visit", lambda now: None)
    CF.write_ahead(NOW); assert got == [["P2"]]


# ------------------------------------------------------------------ ONE RULE: exactly one Part 2 - never two, never none
def _hit(monkeypatch):
    """longlearn's own Part 2 order, with the record of part 1 stood in."""
    monkeypatch.setattr(LL, "films", lambda: {"HIT": {"title": "What If The Door Opened Twice", "yt_id": "vHIT"}}); monkeypatch.setattr(LL, "_part1_short", lambda f: ("HOW PART 1 ENDED: the door closed.", ""))
    monkeypatch.setattr(LL, "_in_hand", lambda f, now: False); import whatifs.reachhelps as RH; monkeypatch.setattr(RH, "_took_down", lambda yt: False)
    import whatifs.notify as NT; monkeypatch.setattr(NT, "send", lambda *a, **k: None)
    first = LL.part2("HIT", "vHIT", 25000, NOW); assert first and LL.part2("HIT", "vHIT", 26000, NOW + D) is None      # a second order of the same film is refused
    i = next(x for x in ST.rows(CF.IDEA) if x["id"] == first); d = CF._js(i); paper("SCP2", iso(NOW), idea=first, first=True, plan={"goes_on": "HIT", "hit": "HIT"}); SPL._row(CF.IDEA, first, NOW, json=SPL._js(dict(d, state="taken")))


def _parts2(now): return sum(1 for r, d in CF.papers() if CF._alive(r) and (d.get("plan") or {}).get("goes_on") == "HIT")


@pytest.mark.parametrize("left", [0, 1, 2])
def test_a_hit_gets_exactly_one_part_2_with_the_month_full_one_place_left_or_a_place_free(month, monkeypatch, left):
    if left == 0: made("M5", NOW - 6 * D)
    if left == 2: monkeypatch.setattr(G, "comic_month", lambda: 7)
    paper("filler", iso(NOW - 6 * D)); _hit(monkeypatch)
    assert CF.room(NOW) and CF.begin(NOW)["id"] == "SCP2" and _parts2(NOW) == 1      # never none: it is begun first, above the number where the month is full (one_more_film)
    CF._close(dict(next(d for r, d in CF.papers() if d["id"] == "SCP2")), "made", NOW + D)
    assert _parts2(NOW + D) == 1 and not any((d.get("plan") or {}).get("goes_on") for d in CF._ready() + CF._ordered())      # never two: nothing of it waits any more
    if left == 0: assert CF.above(NOW) == 1 and not CF.room(NOW + D)      # one above the number, and no second film above it


def test_in_a_full_month_without_the_money_for_one_more_the_part_2_waits_for_the_next_month(month, monkeypatch):
    made("M5", NOW - 6 * D); month[0] = False; _hit(monkeypatch); assert not CF.room(NOW) and CF.room(dt.datetime(2027, 1, 2, 8, tzinfo=dt.timezone.utc))      # no money: no film more, and no place kept
    assert CF.begin(dt.datetime(2027, 1, 2, 8, tzinfo=dt.timezone.utc))["id"] == "SCP2"


# ------------------------------------------------------------------ item 2: nothing holds a place for ever
def test_a_full_stock_is_no_longer_passed_for_a_hit_older_than_ten_days(month):
    for i in range(3): paper(f"A{i}", iso(NOW - 6 * D))
    p2_idea(NOW - 8 * D); runs(public=NOW - 9 * D); assert CF._no_paper(NOW) == ""
    assert CF._no_paper(NOW + 2 * D) == "the stock is full"      # its viewers are gone: it waits for a place like any paper, and still stands first when it is written


def test_a_full_stock_is_no_longer_passed_once_the_part_2_is_public(month):
    for i in range(3): paper(f"A{i}", iso(NOW - 6 * D))
    runs(); idea("H2", NOW - 2 * D, first=True, hit="HIT", ordered=iso(NOW - 2 * D)); assert CF._no_paper(NOW) == ""      # the hit's other follow-up, while the film runs
    made("SCP2", NOW - D, plan={"goes_on": "HIT"}); assert CF._no_paper(NOW) == "the stock is full"


def test_in_the_last_three_days_the_months_last_place_is_anybodys(month):
    paper("filler", iso(NOW - 6 * D)); runs(public=dt.datetime(2026, 12, 27, tzinfo=dt.timezone.utc)); p2_idea(dt.datetime(2026, 12, 28, tzinfo=dt.timezone.utc))
    d = dt.datetime(2026, 12, 29, 8, tzinfo=dt.timezone.utc); assert CF.room(d) and CF.begin(d)["id"] == "filler"      # Job 98's rule: from the 25th
